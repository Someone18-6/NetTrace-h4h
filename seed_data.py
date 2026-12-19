# Synthetic cases. Planted ring: Harlow Corporate Services / 14 Dockside Rd, Valletta / phone +356 2144 0098.
def C(i, date, text, **e):
    return {"id": i, "date": date, "narrative": f"[{date}] {text}", "entities": e}

RING = [
 C(1, "2026-10-02", "Northwind Trading LLC (acct ACC-77120, director Viktor Hale) made six cash deposits of $9,400 in four days, then wired $51,000 to an offshore account. Registered at 14 Dockside Rd, Valletta via registered agent Harlow Corporate Services. Contact phone +356 2144 0098. Outcome: escalated, structuring suspected.",
   people=["Viktor Hale"], companies=["Northwind Trading LLC"], accounts=["ACC-77120"], addresses=["14 Dockside Rd, Valletta"], agents=["Harlow Corporate Services"], phones=["+356 2144 0098"]),
 C(5, "2026-10-23", "Beneficiary Bluewater Logistics Ltd (acct ACC-88231, signatory Maria Ostrova) received three transfers of $9,800 from unrelated senders. Company address is 14 Dockside Rd, Valletta; registered agent Harlow Corporate Services.",
   people=["Maria Ostrova"], companies=["Bluewater Logistics Ltd"], accounts=["ACC-88231"], addresses=["14 Dockside Rd, Valletta"], agents=["Harlow Corporate Services"]),
 C(9, "2026-11-11", "Kestrel Imports LLC (acct ACC-90417, owner Viktor Hale) shows invoices with no shipping records and $9,500 round-trip transfers. Contact phone +356 2144 0098.",
   people=["Viktor Hale"], companies=["Kestrel Imports LLC"], accounts=["ACC-90417"], phones=["+356 2144 0098"]),
 C(12, "2026-11-28", "Orion Freight Ltd (acct ACC-95512, director Daniel Reyes) moved $48,000 to Northwind Trading LLC and Bluewater Logistics Ltd within 48 hours. Registered agent Harlow Corporate Services.",
   people=["Daniel Reyes"], companies=["Orion Freight Ltd", "Northwind Trading LLC", "Bluewater Logistics Ltd"], accounts=["ACC-95512"], agents=["Harlow Corporate Services"]),
]
NOISE_NAMES = [(2,"2026-10-05","Ravi Menon","Menon Textiles","ACC-31002","Hyderabad"),(3,"2026-10-09","Sara Lindqvist","Lindqvist Cafe AB","ACC-31877","Malmo"),
 (4,"2026-10-16","Tomasz Nowak","Nowak Auto Parts","ACC-32410","Gdansk"),(6,"2026-10-28","Aisha Rahman","Rahman Bakery","ACC-33051","Dubai"),
 (7,"2026-11-02","Luis Ortega","Ortega Fresh Produce","ACC-33998","Valencia"),(8,"2026-11-06","Priya Nair","Nair Ayurveda","ACC-34120","Kochi"),
 (10,"2026-11-15","Hannah Cole","Cole Bikes Ltd","ACC-35544","Leeds"),(11,"2026-11-20","Kenji Mori","Mori Ceramics","ACC-36201","Kyoto"),
 (13,"2026-12-02","Oliver Grant","Grant Plumbing","ACC-37066","Perth")]
NOISE = [C(i, d, f"{co} (acct {ac}, owner {p}, {city}) flagged for one large cash deposit. Explained by seasonal sales and documented invoices. Outcome: false positive, closed.",
           people=[p], companies=[co], accounts=[ac], addresses=[f"{city} main street"]) for i, d, p, co, ac, city in NOISE_NAMES]
CASES = sorted(RING + NOISE, key=lambda c: c["id"]) + [
 C(14, "2026-12-05", "Tidewater Consulting FZE (acct ACC-93310, director Daniel Reyes) received $9,700 x4 deposits. No address on file beyond a mail drop.",
   people=["Daniel Reyes"], companies=["Tidewater Consulting FZE"], accounts=["ACC-93310"])]
CASES.sort(key=lambda c: c["id"])
FEEDBACK = ["Investigator feedback on Case 1: structuring just under $10,000 was marked HIGH PRIORITY and confirmed useful.",
            "Investigator feedback on Case 5: a shared registered agent plus a shared address between companies was marked USEFUL.",
            "Investigator feedback on Case 8: a single large cash deposit with matching invoices was marked NOISE."]
DEMO_CASE = ("[2026-12-15] Meridian Shipping Co (acct ACC-98001, director Elena Voss) made five cash deposits of $9,600 in one week and "
             "wired $44,000 to Orion Freight Ltd. Company registered via Harlow Corporate Services. Contact phone +356 2144 0098.")
