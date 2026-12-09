# How to run

Run `python -m streamlit run app.py` from the repository folder. Open **http://localhost:8501**.

# Assumptions I made

- A shipment's latest timestamped row determines its current status; all distinct hubs from its attempt history are shown together and count toward the three-attempt limit. Filtering by any listed hub includes the shipment.
- Customer unreachable and address issue can be retried. The first attempt plus three retries are allowed; after three retries (four total recorded attempts), a nonterminal shipment is returned to the seller.
- A delivered latest outcome is complete and hidden from the action list. Damaged and refused outcomes take precedence over the attempt limit.
- Outcome capitalization and spaces are normalized. Unknown outcomes, including lost in transit, need support review; missing hubs appear as “Unknown hub”.

# One thing the AI got wrong and how I caught it

The first draft counted each CSV row as a separate shipment. I compared repeated `shipment_id` values in the file and changed the dashboard to group the history by shipment, count its attempts, and use its latest record. 
The AI initially counted three total attempts instead of allowing three retries after the initial attempt. I corrected the limit so shipments are returned to the seller after the third retry.


# One bug I hit and how I fixed it

Initially, the dashboard showed only the latest attempt’s hub. After checking shipment histories, I changed the dashboard to list all hubs each shipment visited and include it in the filter for each hub.

# What I would do with more time

Add filters for shipment ID, next action, and latest outcome so the operations team can quickly find specific parcels and prioritize work.
