"""Separately written diagnostic cases. Synthetic, small, and not an independent human benchmark."""
from dataset import DATA, save
items=[]
def add(group,kind,field,choices,questions):
    cs=[dict(path=p,grain=g,definition=d,state=state or "current") for p,g,d,state in choices]
    for i,(desc,label) in enumerate(questions):
        items.append(dict(id=group+"-"+str(i),group=group,domain=group,category=kind,
                          field=field,description=desc,candidates=cs,answer=label))
add("rail","grain","ticket_amt",[
    ("silver.leg.total","journey segment","ticket price copied onto each segment",""),
    ("mart.tickets.ticket_amt","ticket","ticket price collected once",""),
    ("bi.splits.earned","journey segment","fraction of the ticket price attributable to this segment",""),
    ("vault.bookings.total","ticket","original ticket price","retired")],[
    ("Roll up takings without counting connections twice. One row per ticket.","B"),
    ("How much revenue did each individual journey segment earn?","C"),
    ("Print the whole fare again on every segment of the itinerary, for display only.","A"),
    ("Show ticket money.","ASK"),("In GBP after converting foreign exchange per ticket.","NONE")])
add("returns_desk","event","dt",[
    ("ops.rma.started_at","return","buyer requested return",""),
    ("ops.rma.arrived_at","return","warehouse received returned goods",""),
    ("pay.out.done_at","return","refund reached customer card",""),
    ("sys.rma.event_dt","return","import timestamp","")],[
    ("Start the clock when the buyer files the request.","A"),
    ("Date the items physically came back into stock at our warehouse.","B"),
    ("Stop the clock when the cardholder got their money back.","C"),
    ("I need the return date.","ASK"),("When did the courier collect it from the customer's home?","NONE")])
add("donations","currency","gift",[
    ("silver.giving.value","gift","donation in donor's original currency",""),
    ("gold.donation.value_usd","gift","donation converted to USD",""),
    ("gold.donation.value_inr","gift","donation converted to INR",""),
    ("old.donation.value_gbp","gift","donation converted to GBP","retired")],[
    ("Use the number as submitted before any currency conversion.","A"),
    ("Our annual filing uses US dollars per gift.","B"),
    ("Please show the donation in Indian rupees.","C"),
    ("Give me the donation amount.","ASK"),("Show this year's GBP-converted value per gift.","NONE")])
add("subscribers","identifier","subscriber_id",[
    ("app.user.sid","profile","profile identifier unique only inside a tenant",""),
    ("hub.household.hid","household","stable global household key",""),
    ("hub.people.gid","subscriber","stable global subscriber key across apps",""),
    ("events.web.cid","browser","identifier stored in a browser cookie","")],[
    ("Deduplicate people across mobile and web. Count one subscriber just once.","C"),
    ("Count distinct families with at least one paid subscriber.","B"),
    ("Which key ties a series of views to the same browser?","D"),
    ("Which ID should we use?","ASK"),("A stable key for each individual phone device.","NONE")])
add("retail","amount","net_sales",[
    ("m.receipts.value","receipt","subtotal before coupons and before tax",""),
    ("m.receipts.take","receipt","paid amount including tax, after coupons",""),
    ("m.coupons.value","receipt","coupon discount alone",""),
    ("m.receipts.net_sales","receipt","after coupons, excluding tax","")],[
    ("What the shopper paid at the register, including taxes, per receipt.","B"),
    ("Revenue after coupons excluding tax per receipt.","D"),
    ("What was the price before any coupons and before tax?","A"),
    ("Sales total for a receipt.","ASK"),("Net contribution after delivery fees and cost of goods.","NONE")])
add("fulfillment","status","state",[
    ("old.pack.state","parcel","current parcel status","retired"),
    ("ops.pack.state","parcel event","status recorded at each parcel scan",""),
    ("ops.latest.state","parcel","latest status of the parcel",""),
    ("ops.batch.state","dispatch batch","latest batch status","")],[
    ("Just the latest status per parcel.","C"),
    ("Reconstruct every stage the parcel passed through as it was scanned.","B"),
    ("One dispatch batch at a time, tell me where the batch stands now.","D"),
    ("Can I get a status?","ASK"),("Carrier's official reason for an exception.","NONE")])
if __name__=="__main__":
    save(DATA/"stress.jsonl",items)
