# How to run

Run `python -m streamlit run app.py` from the repository folder. Open **http://localhost:8501**.

# Assumptions I made

- A shipment's latest timestamped row determines its current status; all distinct hubs from its attempt history are shown together and count toward the three-attempt limit. Filtering by any listed hub includes the shipment.
- Customer unreachable and address issue can be retried. The first attempt plus three retries are allowed; after three retries (four total recorded attempts), a nonterminal shipment is returned to the seller.
- A delivered latest outcome is complete and hidden from the action list. Damaged and refused outcomes take precedence over the attempt limit.
- Outcome capitalization and spaces are normalized. Unknown outcomes, including lost in transit, need support review; missing hubs appear as “Unknown hub”.

# One thing the AI got wrong and how I caught it

The first draft counted each CSV row as a separate shipment. I compared repeated `shipment_id` values in the file and changed the dashboard to group the history by shipment, count its attempts, and use its latest record.

# One bug I hit and how I fixed it

The first wide interactive table pushed the reason column off the visible area. I switched to a static table so the action and reason are shown together for every shipment.

# What I would do with more time

Add an editable disposition workflow so operations can record a corrected address, a scheduled retry, or a support handoff, then retain that decision history.