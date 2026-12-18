import json,os,re,time,urllib.parse,urllib.request
H={"User-Agent":"TheSeaxPhotoDesk/1.0 (+https://theseax.com/about/)"}
def api(**k):
    k.update(format="json",action="query"); 
    return json.loads(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(k),headers=H),timeout=60).read())
Q=['"Chase" Maldon geograph','"Chase" Heybridge','"Chase" Tiptree','"Chase" Goldhanger','"Chase" Tollesbury','"Chase" Southminster','"Chase" Burnham-on-Crouch','"Chase" Great Totham','"Chase" Wickham Bishops','"The Chase" Essex','"Chase" Witham Essex','"Chase" Kelvedon Essex','"Chase" Colchester','"Chase" Danbury Essex','"Beeleigh Chase"','"Wantz Chase"','"Prittlewell Chase"','"Chase" Rayleigh Essex','"Chase" Steeple Essex','"Chase" Tolleshunt','"street sign" Essex','"Cut-a-thwart Lane" Maldon','"street nameplate" Essex','"Church Road" Essex sign','"Southchurch Rectory Chase"','"Chase" Mundon','"Chase" Althorne','"Chase" Latchingdon']
os.makedirs("/tmp/p",exist_ok=True); seen={}
for q in Q:
    try: r=api(generator="search",gsrsearch=q+" filetype:bitmap",gsrnamespace=6,gsrlimit=25,prop="imageinfo|coordinates",iiprop="url|extmetadata|size",iiurlwidth=640)
    except Exception as e: print(q,e); continue
    for p in (r.get("query",{}).get("pages",{}) or {}).values():
        t=p["title"]; ii=p["imageinfo"][0]; m=ii.get("extmetadata",{})
        c=(p.get("coordinates") or [{}])[0]; lat,lon=c.get("lat"),c.get("lon")
        if t in seen or not re.search(r"chase|sign|thwart",t+str(m.get("ImageDescription",{}).get("value","")),re.I): continue
        if lat and not(51.4<lat<52.1 and -0.02<lon<1.3): continue
        if ii["width"]<600: continue
        seen[t]={"q":q,"t":t,"lat":lat,"lon":lon,"w":ii["width"],"h":ii["height"],"url":ii["url"],"page":ii["descriptionurl"],"artist":re.sub("<[^>]+>","",m.get("Artist",{}).get("value","")),"lic":m.get("LicenseShortName",{}).get("value"),"licurl":m.get("LicenseUrl",{}).get("value"),"desc":re.sub("<[^>]+>","",m.get("ImageDescription",{}).get("value",""))[:300],"date":m.get("DateTimeOriginal",{}).get("value"),"n":len(seen)}
        try: open("/tmp/p/%03d.jpg"%seen[t]["n"],"wb").write(urllib.request.urlopen(urllib.request.Request(ii["thumburl"],headers=H),timeout=60).read())
        except Exception as e: print(t,e)
        time.sleep(.4)
json.dump(list(seen.values()),open("/tmp/p/list.json","w"),indent=1); print(len(seen))

# originals of the two pictures chosen
for t in ("Sign_for_Stock_Chase%2C_Heybridge_-_geograph.org.uk_-_6865693.jpg","On_The_Chase%2C_Osea_Island_-_geograph.org.uk_-_7393001.jpg"):
    try: open("/tmp/p/orig-"+t.split("%")[0]+".jpg","wb").write(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/wiki/Special:FilePath/"+t,headers=H),timeout=90).read())
    except Exception as e: print("orig",t,e)
