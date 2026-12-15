import os
from flask import Flask, render_template
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-only-change-this')
CATEGORIES = [
 ('Restaurantes y cafeterías','restaurantes'),('Tiendas online','tiendas'),('Barberías y peluquerías','barberias'),('Empresas y negocios','empresas'),('Hoteles y alojamientos','hoteles'),('Clínicas y centros profesionales','clinicas'),('Concesionarias y servicios automotores','automotor'),('Fotógrafos y portfolios','portfolios'),('Gimnasios y centros deportivos','gimnasios'),('Catálogos digitales','catalogos')]
STYLES = ['Noir','Aura','Studio','Bold','Luxe','Nova','Terra','Mono','Pulse','Classic']
@app.route('/')
def home(): return render_template('index.html', categories=CATEGORIES)
@app.route('/catalogo')
def catalog(): return render_template('catalog.html', categories=CATEGORIES, styles=STYLES)
@app.route('/servicios')
def services(): return render_template('services.html')
@app.route('/contacto')
def contact(): return render_template('contact.html')
@app.get('/health')
def health(): return {'status':'ok'}
if __name__ == '__main__': app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
