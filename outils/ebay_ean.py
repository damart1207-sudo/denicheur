import json,urllib.parse,urllib.request,amazon_baisses as A
tok=A.ebay_jeton()
d=A.ap("product",domain=4,asin="B0H7XS38R5",stats=1,update=0); p=d["products"][0]
print("@@P",p.get("eanList"),p.get("model"),p.get("partNumber"),p.get("color"),(p.get("stats") or {}).get("current",[])[:3],"dispo",p.get("availabilityAmazon"))
def q(**k):
    k.update(limit=50,filter="buyingOptions:{FIXED_PRICE},itemLocationCountry:FR")
    r=urllib.request.Request("https://api.ebay.com/buy/browse/v1/item_summary/search?"+urllib.parse.urlencode(k),headers={"Authorization":"Bearer "+tok,"X-EBAY-C-MARKETPLACE-ID":"EBAY_FR"})
    return json.loads(urllib.request.urlopen(r,timeout=30).read())
for k in [{"gtin":e} for e in (p.get("eanList") or [])]+[{"q":"cuisinart clicksmart"}]:
    r=q(**k); print("@@Q",k,r.get("total"))
    for i in r.get("itemSummaries",[]): print("@@P",i["price"]["value"],((i.get("shippingOptions") or [{}])[0].get("shippingCost") or {}).get("value"),i.get("condition"),i["title"][:90],i["itemWebUrl"].split("?")[0])
