import sys
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, ".")
from app import create_app

app = create_app()
c = app.test_client()
c.post("/login", data={"password": "1234"})

for url in ["/fournisseurs/nouveau", "/categories/nouveau", "/items/nouveau"]:
    r = c.get(url)
    has_viewport_fix = "maximum-scale=1" in r.get_data(as_text=True)
    print(f"GET {url} : {r.status_code}, viewport corrige : {has_viewport_fix}")

r = c.get("/static/style.css")
css = r.get_data(as_text=True)
print(f"CSS font-size 16px present : {'font-size: 16px' in css}")
print(f"CSS scroll-padding present : {'scroll-padding-top' in css}")
