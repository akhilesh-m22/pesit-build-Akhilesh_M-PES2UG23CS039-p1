from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Failed delivery triage", page_icon="📦", layout="wide")

DATA_FILE = Path(__file__).resolve().parent / "p1_delivery_attempts.csv"
MAX_RETRIES = 3
OUTCOME_LABELS = {
    "CUSTOMER_UNREACHABLE": "Customer unreachable",
    "ADDRESS_ISSUE": "Address issue",
    "DAMAGED": "Damaged",
    "REFUSED": "Refused",
    "DELIVERED": "Delivered",
    "LOST_IN_TRANSIT": "Lost in transit",
}


def decide(row):
    outcome = row["outcome_normalized"]
    attempts = int(row["attempt_count"])

    if outcome == "DELIVERED":
        return "Delivered", "Latest recorded attempt succeeded."
    if outcome == "DAMAGED":
        return "Escalate to support", "Damaged parcel requires support."
    if outcome == "REFUSED":
        return "Return to seller", "Customer refused the parcel."
    if attempts >= MAX_RETRIES + 1:
        return "Return to seller", f"Retry limit reached ({attempts - 1} retries; maximum {MAX_RETRIES})."
    if outcome in {"CUSTOMER_UNREACHABLE", "ADDRESS_ISSUE"}:
        reason = "Customer was unreachable." if outcome == "CUSTOMER_UNREACHABLE" else "Address needs correction or confirmation."
        return "Retry tomorrow", f"{reason} Retry {attempts - 1} of {MAX_RETRIES}."
    return "Escalate to support", f"Unrecognized outcome '{row['outcome']}' needs manual review."


@st.cache_data
def load_decisions(path):
    attempts = pd.read_csv(path, dtype={"shipment_id": "string", "hub": "string", "outcome": "string"})
    required = {"shipment_id", "attempted_at", "outcome", "hub"}
    missing = required.difference(attempts.columns)
    if missing:
        raise ValueError("CSV is missing required columns: " + ", ".join(sorted(missing)))

    attempts["attempted_at"] = pd.to_datetime(attempts["attempted_at"], errors="coerce")
    attempts["outcome"] = attempts["outcome"].fillna("").str.strip()
    attempts["outcome_normalized"] = attempts["outcome"].str.upper().str.replace(r"\s+", "_", regex=True)
    attempts["shipment_id"] = attempts["shipment_id"].fillna("Unknown ID")
    attempts["hub"] = attempts["hub"].fillna("").str.strip().replace("", "Unknown hub")
    attempts = attempts.sort_values(["attempted_at"], kind="stable")
    counts = attempts.groupby("shipment_id", dropna=False).size().rename("attempt_count")
    hub_history = attempts.groupby("shipment_id", dropna=False)["hub"].agg(lambda hubs: " / ".join(dict.fromkeys(hubs))).rename("hub_history")
    latest = attempts.drop_duplicates("shipment_id", keep="last").copy()
    latest = latest.join(counts, on="shipment_id").join(hub_history, on="shipment_id")
    latest["hub"] = latest["hub_history"]
    decisions = latest.apply(decide, axis=1, result_type="expand")
    latest["next_action"] = decisions[0]
    latest["reason"] = decisions[1]
    latest["outcome_label"] = latest["outcome_normalized"].map(OUTCOME_LABELS).fillna(latest["outcome"].replace("", "Unknown"))
    return latest.sort_values(["next_action", "hub", "shipment_id"], kind="stable")


st.title("Failed delivery triage")
st.caption("Evening action list built from the latest recorded attempt for each shipment.")

try:
    decisions = load_decisions(DATA_FILE)
except (OSError, pd.errors.ParserError, ValueError) as exc:
    st.error(f"Could not load the attempts file: {exc}")
    st.stop()

pending = decisions.loc[decisions["next_action"] != "Delivered"].copy()
hub_options = {hub for history in pending["hub_history"] for hub in history.split(" / ")}
hubs = ["All hubs", *sorted(hub_options)]
selected_hub = st.selectbox("Filter by hub", hubs)
visible = pending if selected_hub == "All hubs" else pending.loc[pending["hub_history"].map(lambda hubs: selected_hub in hubs.split(" / "))]

retry_count = int((visible["next_action"] == "Retry tomorrow").sum())
return_count = int((visible["next_action"] == "Return to seller").sum())
escalate_count = int((visible["next_action"] == "Escalate to support").sum())
col1, col2, col3, col4 = st.columns(4)
col1.metric("Undelivered shipments", len(visible))
col2.metric("Retry tomorrow", retry_count)
col3.metric("Return to seller", return_count)
col4.metric("Escalate to support", escalate_count)

st.subheader("Next actions")
if visible.empty:
    st.info("No undelivered shipments for this hub.")
else:
    table = visible[["shipment_id", "hub", "attempt_count", "attempted_at", "outcome_label", "next_action", "reason"]].rename(columns={
        "shipment_id": "Shipment ID",
        "hub": "Hub",
        "attempt_count": "Attempts",
        "attempted_at": "Latest attempt",
        "outcome_label": "Latest outcome",
        "next_action": "Next action",
        "reason": "Reason",
    })
    st.table(table)

with st.expander("How decisions are made"):
    st.markdown(
        "- Damaged parcels go to support.\n"
        "- Refused parcels go back to the seller.\n"
        "- Customer unreachable and address issue are retried until three retries have been used.\n"
        "- After three retries, a nonterminal shipment is returned to the seller.\n"
        "- Delivered shipments are omitted from the action list. Other outcome types are sent to support for manual review."
    )