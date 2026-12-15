import os, sqlite3, secrets, hmac
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, abort, make_response
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or "dev-only-insecure-key-change-before-deploy", SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true", MAX_CONTENT_LENGTH=1_000_000)
CATEGORIES=[("Restaurantes y cafeterías","restaurantes"),("Tiendas online","tiendas"),("Barberías y peluquerías","barberias"),("Empresas y negocios","empresas"),("Hoteles y alojamientos","hoteles"),("Clínicas y centros profesionales","clinicas"),("Automotor","automotor"),("Fotografía y portfolios","portfolios"),("Gimnasios y deporte","gimnasios"),("Catálogos digitales","catalogos")]
STYLES=["Noir","Aura","Studio","Bold","Luxe","Nova","Terra","Mono","Pulse","Classic"]
DESCRIPTIONS={"Noir":"Contraste profundo, tipografía expresiva y una presencia editorial.","Aura":"Luz, degradados sutiles y una experiencia contemporánea.","Studio":"Composición limpia, ordenada y enfocada en el contenido.","Bold":"Titulares contundentes y bloques visuales con personalidad.","Luxe":"Detalles refinados, espacios amplios y acentos dorados.","Nova":"Lenguaje digital vibrante y elementos dinámicos.","Terra":"Materiales cálidos, tonos naturales y cercanía.","Mono":"Minimalismo tipográfico y geometría precisa.","Pulse":"Ritmo visual, energía y llamadas a la acción claras.","Classic":"Estructura atemporal, legibilidad y confianza."}
DB_PATH=os.environ.get("DATABASE_PATH","/var/data/dore.sqlite" if os.path.isdir("/var/data") else "instance/dore.sqlite")
def db():
    Path(DB_PATH).parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(DB_PATH); con.row_factory=sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS concepts(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,category TEXT NOT NULL,style TEXT NOT NULL,description TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1)""")
    return con
def csrf():
    if "csrf" not in session: session["csrf"]=secrets.token_urlsafe(24)
    return session["csrf"]
@app.context_processor
def inject(): return {"csrf_token":csrf,"brand_email":"maxpedvasc22@gmail.com","whatsapp":"https://wa.me/5493874833799"}
@app.before_request
def protect_csrf():
    if request.method=="POST":
        token=request.form.get("csrf_token","")
        if not token or not hmac.compare_digest(token,session.get("csrf","")): abort(400)
@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"]="nosniff"; response.headers["Referrer-Policy"]="strict-origin-when-cross-origin"; response.headers["X-Frame-Options"]="SAMEORIGIN"; response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"]="default-src 'self' https://fonts.googleapis.com https://fonts.gstatic.com; img-src 'self' data: https:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; script-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
    return response
def admin_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if not session.get("admin"): return redirect(url_for("admin_login"))
        return fn(*a,**kw)
    return wrapper
@app.route("/")
def home(): return render_template("index.html",categories=CATEGORIES)
@app.route("/catalogo")
def catalog():
    con=db(); rows=con.execute("SELECT * FROM concepts WHERE active=1 ORDER BY id DESC").fetchall(); con.close()
    concepts=[dict(r) for r in rows]
    if not concepts: concepts=[{"title":f"{style} · {name}","category":slug,"category_name":name,"style":style,"description":DESCRIPTIONS[style],"id":f"{slug}-{style.lower()}"} for name,slug in CATEGORIES for style in STYLES]
    else:
        for c in concepts: c["category_name"]=dict((s,n) for n,s in CATEGORIES).get(c["category"],c["category"])
    return render_template("catalog.html",categories=CATEGORIES,styles=STYLES,concepts=concepts)
@app.route("/servicios")
def services(): return render_template("services.html")
@app.route("/contacto")
def contact(): return render_template("contact.html")
@app.route("/rueda-3d")
def wheel(): return render_template("wheel.html",categories=CATEGORIES)
@app.route("/personalizador")
def configurator(): return render_template("configurator.html",categories=CATEGORIES,styles=STYLES)
@app.route("/demo/<category>/<style>")
def demo(category,style):
    if category not in [s for _,s in CATEGORIES] or style not in [s.lower() for s in STYLES]: abort(404)
    name=dict((s,n) for n,s in CATEGORIES)[category]; style_name=next(s for s in STYLES if s.lower()==style)
    return render_template("demo.html",category=name,style=style_name,description=DESCRIPTIONS[style_name])
@app.route("/admin",methods=["GET","POST"])
def admin_login():
    if session.get("admin"): return redirect(url_for("admin_dashboard"))
    configured=os.environ.get("ADMIN_PASSWORD")
    error=None
    if request.method=="POST":
        if not configured: error="Configurá ADMIN_PASSWORD en Render para habilitar el panel."
        elif hmac.compare_digest(request.form.get("password",""),configured):
            session.clear(); session["admin"]=True; session["csrf"]=secrets.token_urlsafe(24); return redirect(url_for("admin_dashboard"))
        else: error="La contraseña no es correcta."
    return render_template("admin_login.html",error=error,enabled=bool(configured))
@app.route("/admin/panel",methods=["GET","POST"])
@admin_required
def admin_dashboard():
    con=db()
    if request.method=="POST":
        action=request.form.get("action")
        if action=="add":
            title=request.form.get("title","").strip()[:80]; category=request.form.get("category",""); style=request.form.get("style","")
            desc=request.form.get("description","").strip()[:300]
            if title and category in [s for _,s in CATEGORIES] and style in STYLES:
                con.execute("INSERT INTO concepts(title,category,style,description) VALUES(?,?,?,?)",(title,category,style,desc))
        elif action=="toggle":
            con.execute("UPDATE concepts SET active=1-active WHERE id=?",(request.form.get("id"),))
        elif action=="delete":
            con.execute("DELETE FROM concepts WHERE id=?",(request.form.get("id"),))
        con.commit()
    rows=con.execute("SELECT * FROM concepts ORDER BY id DESC").fetchall(); con.close()
    return render_template("admin_dashboard.html",concepts=rows,categories=CATEGORIES,styles=STYLES)
@app.post("/admin/salir")
@admin_required
def admin_logout(): session.clear(); return redirect(url_for("home"))
@app.get("/health")
def health(): return {"status":"ok","service":"dore-web-studio"}
@app.get("/robots.txt")
def robots(): return "User-agent: *\nAllow: /\nDisallow: /admin\nSitemap: "+request.url_root.rstrip("/")+"/sitemap.xml\n",200,{"Content-Type":"text/plain"}
@app.get("/sitemap.xml")
def sitemap():
    urls=["","catalogo","servicios","contacto","rueda-3d","personalizador"]
    xml='<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f"<url><loc>{request.url_root.rstrip('/')}/{u}</loc></url>" for u in urls)+"</urlset>"
    return make_response(xml,200,{"Content-Type":"application/xml"})
@app.errorhandler(404)
def not_found(e): return render_template("404.html"),404
@app.errorhandler(400)
def bad_request(e): return "Solicitud no válida. Recargá la página e intentá nuevamente.",400
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
