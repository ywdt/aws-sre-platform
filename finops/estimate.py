import os
from decimal import Decimal as D

hours = D(os.getenv("HOURS", "730"))
rate = D(os.getenv("HOURLY", "0.0208"))
storage = D(os.getenv("GP3", ".08"))
egress = D(os.getenv("BILLABLE_GB", "0")) * D(os.getenv("PER_GB", ".09"))
total = hours*(rate+D(".005")+12*storage/730)+egress
print(f"Illustrative gross USD for {hours} hours: {total:.4f} (before credits, tax and extras)")
if os.getenv("MEASURED_RPS"):
    print("USD per million at continuous rate:", total*1000000/(D(os.environ["MEASURED_RPS"])*3600*hours))
