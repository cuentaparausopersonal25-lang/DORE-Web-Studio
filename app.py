import os, sqlite3, secrets, hmac, json, re
from datetime import datetime, timezone
from urllib.parse import quote as urlquote
from io import BytesIO
from html import escape
from pathlib import Path
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, abort, make_response, send_file
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or "dev-only-insecure-key-change-before-deploy", SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("RENDER") == "true", MAX_CONTENT_LENGTH=1_000_000)
CATEGORIES=[("Restaurantes y cafeterías","restaurantes"),("Tiendas online","tiendas"),("Barberías y peluquerías","barberias"),("Empresas y negocios","empresas"),("Hoteles y alojamientos","hoteles"),("Clínicas y centros profesionales","clinicas"),("Automotor","automotor"),("Fotografía y portfolios","portfolios"),("Gimnasios y deporte","gimnasios"),("Catálogos digitales","catalogos")]
STYLES=["Noir","Aura","Studio","Bold","Luxe","Nova","Terra","Mono","Pulse","Classic"]
SERVICES=[{"slug":"landing-pages","name":"Landing pages","description":"Páginas enfocadas en una propuesta, campaña o servicio específico.","problem":"Ayuda a presentar una oferta concreta y orientar al visitante hacia una acción principal.","includes":["Estructura enfocada en un objetivo","Diseño adaptable a celulares y computadoras","Secciones y llamadas a la acción acordadas","Formulario o contacto cuando corresponda"],"extras":["Integraciones de campañas","Automatizaciones","Secciones adicionales"]},{"slug":"sitios-corporativos","name":"Páginas corporativas","description":"Una presencia institucional para presentar la organización, sus servicios y canales de contacto.","problem":"Organiza la información de una empresa y facilita que clientes potenciales conozcan su propuesta.","includes":["Página principal y secciones institucionales","Presentación de servicios","Información de contacto","Diseño responsive y SEO básico"],"extras":["Áreas privadas","Idiomas adicionales","Integraciones externas"]},{"slug":"catalogos-digitales","name":"Catálogos digitales","description":"Productos y servicios organizados en una experiencia visual y fácil de recorrer.","problem":"Permite mostrar una oferta sin depender de listas dispersas o archivos enviados manualmente.","includes":["Categorías y fichas de productos","Imágenes y descripciones provistas","Consultas por WhatsApp cuando corresponda","Diseño adaptable"],"extras":["Filtros avanzados","Catálogos ampliados","Gestión de productos"]},{"slug":"tiendas-online","name":"Tiendas online","description":"Experiencias de comercio electrónico preparadas según los medios y procesos acordados.","problem":"Centraliza la presentación de productos y puede facilitar un proceso de compra digital.","includes":["Estructura de tienda y productos","Diseño responsive","Flujo de consulta o compra según alcance","Configuración de contenidos acordados"],"extras":["Pasarelas de pago","Gestión de stock","Envíos e integraciones logísticas"]},{"slug":"diseno-personalizado","name":"Diseño personalizado","description":"Una dirección visual creada a partir de la identidad, los objetivos y las referencias del proyecto.","problem":"Evita adaptar la marca a una plantilla que no representa sus necesidades.","includes":["Relevamiento visual","Propuesta de estructura","Sistema de estilos y componentes","Diseño de páginas acordadas"],"extras":["Identidad visual ampliada","Ilustraciones originales","Prototipos interactivos"]},{"slug":"mantenimiento","name":"Mantenimiento","description":"Acompañamiento técnico para revisar y conservar el sitio según un alcance definido.","problem":"Ayuda a organizar tareas periódicas y atender ajustes posteriores a la publicación.","includes":["Revisión de funcionamiento acordada","Actualizaciones incluidas en el plan","Canal de solicitud de cambios"],"extras":["Monitoreo ampliado","Copias externas","Soporte prioritario"]},{"slug":"actualizaciones","name":"Actualizaciones","description":"Cambios de contenido, secciones o funcionalidades sobre un sitio existente.","problem":"Permite mantener la información y la experiencia alineadas con la actividad del negocio.","includes":["Revisión de solicitud","Estimación del cambio","Implementación de tareas aprobadas"],"extras":["Nuevas secciones","Carga masiva de contenido","Rediseño de páginas"]},{"slug":"seo","name":"SEO","description":"Mejoras técnicas y de contenido para facilitar la comprensión del sitio por buscadores.","problem":"Ordena títulos, descripciones y estructura para mejorar la base técnica de visibilidad orgánica.","includes":["Títulos y metadescripciones","Encabezados semánticos","Sitemap y robots cuando corresponda","Textos alternativos"],"extras":["Investigación de palabras clave","SEO local ampliado","Seguimiento y reportes"]},{"slug":"integraciones","name":"Integraciones externas","description":"Conexión del sitio con herramientas y servicios de terceros cuando sus APIs lo permiten.","problem":"Reduce tareas manuales y conecta la web con procesos que ya utiliza el negocio.","includes":["Revisión de viabilidad técnica","Configuración de la integración acordada","Prueba de flujo y documentación básica"],"extras":["CRM","Reservas","Automatizaciones y servicios externos"]}]
DESCRIPTIONS={"Noir":"Contraste profundo, tipografía expresiva y una presencia editorial.","Aura":"Luz, degradados sutiles y una experiencia contemporánea.","Studio":"Composición limpia, ordenada y enfocada en el contenido.","Bold":"Titulares contundentes y bloques visuales con personalidad.","Luxe":"Detalles refinados, espacios amplios y acentos dorados.","Nova":"Lenguaje digital vibrante y elementos dinámicos.","Terra":"Materiales cálidos, tonos naturales y cercanía.","Mono":"Minimalismo tipográfico y geometría precisa.","Pulse":"Ritmo visual, energía y llamadas a la acción claras.","Classic":"Estructura atemporal, legibilidad y confianza."}
WHEEL_STYLES=["luxe","aura","studio","bold","noir","nova","terra","mono","pulse","classic"]
WHEEL_IMAGES=[
 "https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1497366754035-f200968a6e72?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1492144534655-ae79c964c9d7?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1492691527719-9d1e07e534b4?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1534438327276-14e5300c3a48?auto=format&fit=crop&w=900&q=85",
 "https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=900&q=85"
]
DEMO_DATA={
 "restaurantes":{"brand":"Casa Oliva","accent":"#c59a54","hero":"https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=1500&q=90","image_alt":"Interior cálido de restaurante con mesas preparadas","photo_caption":"COCINA DE TEMPORADA · MOMENTOS PARA COMPARTIR","eyebrow":"COCINA DE ESTACIÓN · SABORES CON IDENTIDAD","headline":"Una mesa llena<br>de <em>historias.</em>","description":"Una propuesta gastronómica donde los ingredientes de estación, la cocina honesta y los buenos encuentros son protagonistas.","cta":"Descubrí nuestra propuesta","proof":"PRODUCTO LOCAL · COCINA DE AUTOR","intro_kicker":"NUESTRA FILOSOFÍA","intro_title":"El sabor está en<br><em>los pequeños detalles.</em>","intro_text":"Una carta pensada para disfrutar sin apuro: ingredientes frescos, recetas cuidadas y un ambiente que invita a quedarse.","nav":["Nosotros","Experiencias","Contacto"],"features":[{"kicker":"LA CARTA","title":"Platos para recordar","text":"Una selección de sabores de temporada, elaborados con dedicación y productos frescos.","image":"https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=900&q=85"},{"kicker":"EL ESPACIO","title":"Un lugar para encontrarse","text":"Un ambiente cálido para una cena especial, una celebración o una pausa en el día.","image":"https://images.unsplash.com/photo-1414235077428-338989a2e8c0?auto=format&fit=crop&w=900&q=85"},{"kicker":"RESERVAS","title":"Tu mesa te espera","text":"Consultá disponibilidad y organizá tu próxima visita de manera simple.","image":"https://images.unsplash.com/photo-1742395811938-21dce60be36b?auto=format&fit=crop&fm=jpg&q=85&w=1200"}],"quote":"Los mejores momentos<br>siempre tienen <em>un lugar.</em>","contact_title":"Guardamos un lugar para vos.","contact_text":"Escribinos para consultar horarios, carta y reservas."},
 "tiendas":{"brand":"NÓRDICA Market","accent":"#b99b73","hero":"https://images.unsplash.com/photo-1441986300917-64674bd600d8?auto=format&fit=crop&w=1500&q=90","image_alt":"Interior de tienda de diseño contemporáneo","photo_caption":"OBJETOS ELEGIDOS · DISEÑO PARA TODOS LOS DÍAS","eyebrow":"OBJETOS · DISEÑO · VIDA COTIDIANA","headline":"Elegí menos.<br>Elegí <em>mejor.</em>","description":"Una tienda curada de objetos funcionales y piezas especiales para transformar los espacios cotidianos.","cta":"Explorar colección","proof":"COLECCIÓN CURADA · ESTILO ATEMPORAL","intro_kicker":"NUESTRA SELECCIÓN","intro_title":"Piezas que encuentran<br><em>su lugar.</em>","intro_text":"Diseño funcional, materiales nobles y una selección pensada para acompañar tu día a día.","nav":["Nosotros","Colección","Contacto"],"features":[{"kicker":"HOGAR","title":"Objetos con propósito","text":"Detalles que combinan belleza, utilidad y materiales elegidos.","image":"https://images.unsplash.com/photo-1490312278390-ab64016e0aa9?auto=format&fit=crop&w=900&q=85"},{"kicker":"DISEÑO","title":"Líneas simples","text":"Una estética serena que se integra con distintos estilos de vida.","image":"https://images.unsplash.com/photo-1494438639946-1ebd1d20bf85?auto=format&fit=crop&w=900&q=85"},{"kicker":"NOVEDADES","title":"Descubrí lo nuevo","text":"Una colección que se renueva con objetos seleccionados cuidadosamente.","image":"https://images.unsplash.com/photo-1490312278390-ab64016e0aa9?auto=format&fit=crop&w=900&q=85"}],"quote":"Lo cotidiano también<br>puede ser <em>extraordinario.</em>","contact_title":"Encontrá tu próxima pieza favorita.","contact_text":"Consultá por productos, disponibilidad y envíos."},
 "barberias":{"brand":"Distrito Barber","accent":"#c69a5b","hero":"https://images.unsplash.com/photo-1503951914875-452162b0f3f1?auto=format&fit=crop&w=1500&q=90","image_alt":"Sillón y espacio de barbería profesional","photo_caption":"CORTE · ESTILO · PERSONALIDAD","eyebrow":"BARBERÍA CONTEMPORÁNEA · DESDE 2018","headline":"Tu estilo.<br>Tus reglas.<br><em>Tu momento.</em>","description":"Un espacio dedicado al cuidado personal, los buenos cortes y los detalles que definen tu identidad.","cta":"Reservar un turno","proof":"ATENCIÓN PERSONALIZADA · ESTILO PROPIO","intro_kicker":"EL OFICIO","intro_title":"Técnica precisa.<br><em>Estilo auténtico.</em>","intro_text":"Cada servicio empieza por escucharte. Buscamos el corte y el cuidado que mejor acompañen tu estilo.","nav":["Nosotros","Servicios","Contacto"],"features":[{"kicker":"CORTE","title":"Cortes clásicos y actuales","text":"Asesoramiento de estilo y terminaciones cuidadas para cada persona.","image":"https://images.unsplash.com/photo-1621605815971-fbc98d665033?auto=format&fit=crop&w=900&q=85"},{"kicker":"BARBA","title":"Ritual de barbería","text":"Perfilado, cuidado y atención al detalle en cada visita.","image":"https://images.unsplash.com/photo-1622286342621-4bd786c2447c?auto=format&fit=crop&w=900&q=85"},{"kicker":"TURNOS","title":"Reservá tu momento","text":"Coordiná tu visita y elegí el servicio que necesitás.","image":"https://images.unsplash.com/photo-1599351431202-1e0f0137899a?auto=format&fit=crop&w=900&q=85"}],"quote":"La confianza también<br>se lleva <em>en el estilo.</em>","contact_title":"Nos vemos en la barbería.","contact_text":"Consultá horarios y disponibilidad de turnos."},
 "empresas":{"brand":"Atelier Norte","accent":"#c9a66b","hero":"https://images.unsplash.com/photo-1497366754035-f200968a6e72?auto=format&fit=crop&w=1500&q=90","image_alt":"Oficina de arquitectura contemporánea y luminosa","photo_caption":"ESTRATEGIA · IDENTIDAD · CRECIMIENTO","eyebrow":"ESTUDIO CREATIVO · ESTRATEGIA Y DISEÑO","headline":"Ideas claras.<br>Marcas con <em>dirección.</em>","description":"Acompañamos a organizaciones y equipos a convertir desafíos complejos en experiencias simples, coherentes y memorables.","cta":"Conocer el estudio","proof":"ESTRATEGIA · DISEÑO · COLABORACIÓN","intro_kicker":"NUESTRA MIRADA","intro_title":"Diseño con intención.<br><em>Resultados con sentido.</em>","intro_text":"Combinamos pensamiento estratégico, diseño y tecnología para construir una presencia sólida y consistente.","nav":["Nosotros","Especialidades","Contacto"],"features":[{"kicker":"ESTRATEGIA","title":"Una dirección compartida","text":"Entendemos objetivos, audiencias y oportunidades antes de diseñar.","image":"https://images.unsplash.com/photo-1524758631624-e2822e304c36?auto=format&fit=crop&w=900&q=85"},{"kicker":"IDENTIDAD","title":"Sistemas visuales coherentes","text":"Creamos lenguajes visuales que conectan cada punto de contacto.","image":"https://images.unsplash.com/photo-1497366811353-6870744d04b2?auto=format&fit=crop&w=900&q=85"},{"kicker":"DIGITAL","title":"Experiencias útiles","text":"Sitios claros, accesibles y preparados para acompañar el crecimiento.","image":"https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=900&q=85"}],"quote":"Una buena idea merece<br>una gran <em>ejecución.</em>","contact_title":"Pensemos el próximo paso.","contact_text":"Contanos sobre tu organización y el desafío que querés resolver."},
 "hoteles":{"brand":"Refugio del Valle","accent":"#b99a70","hero":"https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=1500&q=90","image_alt":"Hotel boutique con piscina y entorno natural","photo_caption":"HOSPITALIDAD · DESCANSO · NATURALEZA","eyebrow":"HOTEL BOUTIQUE · UNA PAUSA DISTINTA","headline":"Bajá el ritmo.<br>Volvé a <em>disfrutar.</em>","description":"Un refugio pensado para descansar, conectar con el entorno y disfrutar cada momento de la estadía.","cta":"Consultar estadía","proof":"DESCANSO · HOSPITALIDAD · EXPERIENCIAS","intro_kicker":"EL REFUGIO","intro_title":"Un lugar para<br><em>desconectar.</em>","intro_text":"Espacios confortables, atención cercana y experiencias que invitan a descubrir el destino a tu propio ritmo.","nav":["El refugio","Habitaciones","Contacto"],"features":[{"kicker":"HABITACIONES","title":"Descanso a tu manera","text":"Ambientes serenos, detalles cálidos y comodidad para una estadía especial.","image":"https://images.unsplash.com/photo-1611892440504-42a792e24d32?auto=format&fit=crop&w=900&q=85"},{"kicker":"EXPERIENCIAS","title":"El entorno te espera","text":"Momentos para disfrutar del paisaje, la gastronomía y el aire libre.","image":"https://images.unsplash.com/photo-1470770841072-f978cf4d019e?auto=format&fit=crop&w=900&q=85"},{"kicker":"RESERVAS","title":"Planificá tu visita","text":"Consultá fechas, servicios y opciones para tu próxima escapada.","image":"https://images.unsplash.com/photo-1571896349842-33c89424de2d?auto=format&fit=crop&w=900&q=85"}],"quote":"Hay lugares que<br>te invitan a <em>quedarte.</em>","contact_title":"Tu próxima escapada empieza acá.","contact_text":"Consultá disponibilidad y detalles de tu estadía."},
 "clinicas":{"brand":"Clínica Armonía","accent":"#6e9d98","hero":"https://images.unsplash.com/photo-1519494026892-80bbd2d6fd0d?auto=format&fit=crop&w=1500&q=90","image_alt":"Recepción luminosa de centro médico","photo_caption":"CUIDADO PROFESIONAL · ATENCIÓN HUMANA","eyebrow":"SALUD INTEGRAL · ATENCIÓN PROFESIONAL","headline":"Cuidarte bien<br>empieza con <em>escucharte.</em>","description":"Un espacio de atención integral que combina conocimiento profesional, tecnología y cercanía humana.","cta":"Consultar atención","proof":"ATENCIÓN CERCANA · EQUIPO PROFESIONAL","intro_kicker":"NUESTRO COMPROMISO","intro_title":"Profesionalismo con<br><em>calidez humana.</em>","intro_text":"Información clara, orientación responsable y una experiencia de atención organizada desde el primer contacto.","nav":["La clínica","Especialidades","Contacto"],"features":[{"kicker":"ESPECIALIDADES","title":"Atención coordinada","text":"Conocé las áreas de atención y encontrá la información que necesitás.","image":"https://images.unsplash.com/photo-1576091160399-112ba8d25d1d?auto=format&fit=crop&w=900&q=85"},{"kicker":"EQUIPO","title":"Personas que acompañan","text":"Un enfoque humano y profesional en cada etapa de la atención.","image":"https://images.unsplash.com/photo-1551601651-2a8555f1a136?auto=format&fit=crop&w=900&q=85"},{"kicker":"TURNOS","title":"Información simple","text":"Consultá cómo solicitar un turno y qué documentación preparar.","image":"https://images.unsplash.com/photo-1584982751601-97dcc096659c?auto=format&fit=crop&w=900&q=85"}],"quote":"Cuidar es también<br>estar <em>cerca.</em>","contact_title":"Estamos para orientarte.","contact_text":"Consultá canales de atención, horarios y turnos."},
 "automotor":{"brand":"MOTOR Haus","accent":"#d1a75d","hero":"https://images.unsplash.com/photo-1492144534655-ae79c964c9d7?auto=format&fit=crop&w=1500&q=90","image_alt":"Automóvil deportivo en estudio fotográfico","photo_caption":"INGENIERÍA · DISEÑO · MOVIMIENTO","eyebrow":"AUTOMOTOR · PASIÓN POR EL DETALLE","headline":"Sentí el camino.<br>Elegí tu <em>próximo destino.</em>","description":"Una experiencia automotriz para descubrir vehículos, comparar opciones y encontrar el modelo que acompaña tu camino.","cta":"Explorar vehículos","proof":"SELECCIÓN · ASESORAMIENTO · CONFIANZA","intro_kicker":"MÁS QUE UN VEHÍCULO","intro_title":"Tecnología y diseño<br><em>en movimiento.</em>","intro_text":"Información clara, imágenes protagonistas y asesoramiento para tomar una decisión con confianza.","nav":["La propuesta","Modelos","Contacto"],"features":[{"kicker":"MODELOS","title":"Diseño que se destaca","text":"Explorá características y encontrá el vehículo que va con vos.","image":"https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=900&q=85"},{"kicker":"DETALLES","title":"Cada línea importa","text":"Una mirada cercana a diseño, tecnología y equipamiento.","image":"https://images.unsplash.com/photo-1503739903239-8b6e64c3b185?auto=format&fit=crop&w=900&q=85"},{"kicker":"ASESORAMIENTO","title":"Tu próxima decisión","text":"Hablemos sobre opciones, disponibilidad y alternativas.","image":"https://images.unsplash.com/photo-1489824904134-891ab64532f1?auto=format&fit=crop&w=900&q=85"}],"quote":"El camino es tuyo.<br>Elegí cómo <em>recorrerlo.</em>","contact_title":"Encontrá tu próximo vehículo.","contact_text":"Consultá por modelos, características y disponibilidad."},
 "portfolios":{"brand":"Luz de Autor","accent":"#c4a16a","hero":"https://images.unsplash.com/photo-1492691527719-9d1e07e534b4?auto=format&fit=crop&w=1500&q=90","image_alt":"Fotógrafa trabajando con cámara profesional","photo_caption":"FOTOGRAFÍA · MIRADAS · RELATOS","eyebrow":"FOTOGRAFÍA Y DIRECCIÓN VISUAL","headline":"Historias que<br>merecen ser <em>miradas.</em>","description":"Un portfolio visual para presentar proyectos, contar procesos y convertir imágenes en una experiencia editorial.","cta":"Ver selección","proof":"PORTFOLIO · PROYECTOS · PROCESO CREATIVO","intro_kicker":"LA MIRADA","intro_title":"Cada imagen guarda<br><em>una historia.</em>","intro_text":"Una selección de trabajos y proyectos presentados con espacio, ritmo y una narrativa visual propia.","nav":["Portfolio","Proceso","Contacto"],"features":[{"kicker":"EDITORIAL","title":"Luz y composición","text":"Series fotográficas que exploran atmósferas, formas y emociones.","image":"https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=900&q=85"},{"kicker":"RETRATOS","title":"Personas reales","text":"Retratos que buscan capturar gestos, personalidad y momentos únicos.","image":"https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=900&q=85"},{"kicker":"PROYECTOS","title":"Una historia detrás","text":"Descubrí el proceso y el concepto detrás de cada trabajo seleccionado.","image":"https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=900&q=85"}],"quote":"No es solo lo que ves.<br>Es lo que te <em>hace sentir.</em>","contact_title":"Creemos algo para recordar.","contact_text":"Consultá por sesiones, proyectos y colaboraciones."},
 "gimnasios":{"brand":"NOVA Training","accent":"#c79a53","hero":"https://images.unsplash.com/photo-1534438327276-14e5300c3a48?auto=format&fit=crop&w=1500&q=90","image_alt":"Gimnasio moderno con equipamiento de entrenamiento","photo_caption":"MOVIMIENTO · CONSTANCIA · EVOLUCIÓN","eyebrow":"ENTRENAMIENTO · FUERZA · COMUNIDAD","headline":"Tu próximo nivel<br>empieza con <em>hoy.</em>","description":"Un espacio para entrenar con objetivos claros, acompañamiento profesional y una comunidad que impulsa tu progreso.","cta":"Conocé el espacio","proof":"ENTRENAMIENTO · ACOMPAÑAMIENTO · ENERGÍA","intro_kicker":"LA FILOSOFÍA NOVA","intro_title":"Progreso real.<br><em>A tu propio ritmo.</em>","intro_text":"Planes de entrenamiento, espacios preparados y acompañamiento para construir hábitos sostenibles.","nav":["El club","Actividades","Contacto"],"features":[{"kicker":"FUERZA","title":"Entrená con intención","text":"Rutinas y equipamiento para trabajar tus objetivos de manera progresiva.","image":"https://images.unsplash.com/photo-1581009146145-b5ef050c2e1e?auto=format&fit=crop&w=900&q=85"},{"kicker":"MOVIMIENTO","title":"Energía en cada sesión","text":"Actividades para desarrollar resistencia, movilidad y bienestar.","image":"https://images.unsplash.com/photo-1517836357463-d25dfeac3438?auto=format&fit=crop&w=900&q=85"},{"kicker":"COMUNIDAD","title":"Un espacio que motiva","text":"Entrená acompañado y encontrá el impulso para sostener tu progreso.","image":"https://images.unsplash.com/photo-1534258936925-c58bed479fcb?auto=format&fit=crop&w=900&q=85"}],"quote":"La constancia convierte<br>intenciones en <em>cambios.</em>","contact_title":"Empezá a moverte con NOVA.","contact_text":"Consultá actividades, horarios y opciones de entrenamiento."},
 "catalogos":{"brand":"Forma Objects","accent":"#b89b72","hero":"https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=1500&q=90","image_alt":"Selección de productos cuidadosamente dispuestos","photo_caption":"COLECCIONES · DETALLES · PRODUCTOS","eyebrow":"CATÁLOGO DIGITAL · PRODUCTOS SELECCIONADOS","headline":"Todo lo que buscás.<br>En un solo <em>lugar.</em>","description":"Un catálogo visual y ordenado para descubrir productos, comparar detalles y consultar de manera directa.","cta":"Descubrir productos","proof":"CATÁLOGO VISUAL · CONSULTA DIRECTA","intro_kicker":"UNA SELECCIÓN CLARA","intro_title":"Encontrá lo que<br><em>estás buscando.</em>","intro_text":"Productos organizados por colecciones, fotografías protagonistas y datos esenciales para elegir con tranquilidad.","nav":["Colecciones","Detalles","Contacto"],"features":[{"kicker":"COLECCIONES","title":"Todo en su lugar","text":"Categorías claras para recorrer la selección de forma intuitiva.","image":"https://images.unsplash.com/photo-1490312278390-ab64016e0aa9?auto=format&fit=crop&w=900&q=85"},{"kicker":"DETALLES","title":"Información útil","text":"Características y fotografías que ayudan a conocer cada producto.","image":"https://images.unsplash.com/photo-1494438639946-1ebd1d20bf85?auto=format&fit=crop&w=900&q=85"},{"kicker":"CONSULTAS","title":"Una compra más simple","text":"Un canal directo para consultar disponibilidad y recibir asesoramiento.","image":"https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=900&q=85"}],"quote":"Una buena elección<br>empieza por <em>descubrir.</em>","contact_title":"Consultá por tu selección.","contact_text":"Escribinos para conocer disponibilidad y detalles."}
}
DB_PATH=os.environ.get("DATABASE_PATH","/var/data/dore.sqlite" if os.path.isdir("/var/data") else "instance/dore.sqlite")
def ars(value): return "$"+format(int(value or 0),",").replace(",",".")
def db():
    Path(DB_PATH).parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(DB_PATH); con.row_factory=sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS concepts(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,category TEXT NOT NULL,style TEXT NOT NULL,description TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1)""")
    con.execute("""CREATE TABLE IF NOT EXISTS category_prices(slug TEXT PRIMARY KEY,label TEXT NOT NULL,amount INTEGER NOT NULL,active INTEGER NOT NULL DEFAULT 1,updated_at TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS price_history(id INTEGER PRIMARY KEY AUTOINCREMENT,category_slug TEXT NOT NULL,old_amount INTEGER NOT NULL,new_amount INTEGER NOT NULL,changed_at TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS price_extras(id INTEGER PRIMARY KEY AUTOINCREMENT,label TEXT NOT NULL,description TEXT NOT NULL DEFAULT '',amount INTEGER NOT NULL,active INTEGER NOT NULL DEFAULT 1,updated_at TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS quotes(id TEXT PRIMARY KEY,customer TEXT NOT NULL,category TEXT NOT NULL,style TEXT NOT NULL,base_amount INTEGER NOT NULL,extras_json TEXT NOT NULL,total INTEGER NOT NULL,description TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Pendiente',created_at TEXT NOT NULL,discount_amount INTEGER NOT NULL DEFAULT 0,promotion_label TEXT NOT NULL DEFAULT '')""")
    con.execute("""CREATE TABLE IF NOT EXISTS promotions(id INTEGER PRIMARY KEY AUTOINCREMENT,label TEXT NOT NULL,discount_type TEXT NOT NULL,amount INTEGER NOT NULL,starts_at TEXT NOT NULL,ends_at TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1,created_at TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS inquiries(id TEXT PRIMARY KEY,name TEXT NOT NULL,business TEXT NOT NULL,phone TEXT NOT NULL,email TEXT NOT NULL,project_type TEXT NOT NULL,description TEXT NOT NULL,budget TEXT NOT NULL,reference_links TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Nueva',created_at TEXT NOT NULL)""")
    quote_columns={row["name"] for row in con.execute("PRAGMA table_info(quotes)").fetchall()}
    if "discount_amount" not in quote_columns: con.execute("ALTER TABLE quotes ADD COLUMN discount_amount INTEGER NOT NULL DEFAULT 0")
    if "promotion_label" not in quote_columns: con.execute("ALTER TABLE quotes ADD COLUMN promotion_label TEXT NOT NULL DEFAULT ''")
    initial_prices={"restaurantes":65000,"tiendas":120000,"barberias":55000,"empresas":75000,"hoteles":95000,"clinicas":85000,"automotor":75000,"portfolios":55000,"gimnasios":65000,"catalogos":45000}
    now=datetime.now(timezone.utc).isoformat()
    for label,slug in CATEGORIES:
        con.execute("INSERT OR IGNORE INTO category_prices(slug,label,amount,active,updated_at) VALUES(?,?,?,?,?)",(slug,label,initial_prices[slug],1,now))
    return con
def csrf():
    if "csrf" not in session: session["csrf"]=secrets.token_urlsafe(24)
    return session["csrf"]
@app.context_processor
def inject():
    return {"csrf_token":csrf,"brand_email":"maxpedvasc22@gmail.com","whatsapp":"https://wa.me/5493874833799","ars":ars}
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
def home():
    return render_template("index.html",categories=CATEGORIES,wheel_styles=WHEEL_STYLES,wheel_images=WHEEL_IMAGES)
@app.route("/catalogo")
def catalog():
    con=db(); rows=con.execute("SELECT * FROM concepts WHERE active=1 ORDER BY id DESC").fetchall(); con.close()
    concepts=[dict(r) for r in rows]
    if not concepts: concepts=[{"title":f"{style} · {name}","category":slug,"category_name":name,"style":style,"description":DESCRIPTIONS[style],"id":f"{slug}-{style.lower()}"} for name,slug in CATEGORIES for style in STYLES]
    else:
        for c in concepts: c["category_name"]=dict((s,n) for n,s in CATEGORIES).get(c["category"],c["category"])
    for concept in concepts:
        category_data=DEMO_DATA.get(concept["category"],DEMO_DATA["restaurantes"])
        image_pool=[category_data["hero"]]+[item["image"] for item in category_data["features"]]
        style_index=STYLES.index(concept["style"]) if concept["style"] in STYLES else 0
        concept["image"]=image_pool[style_index % len(image_pool)]
    return render_template("catalog.html",categories=CATEGORIES,styles=STYLES,concepts=concepts)
@app.route("/servicios")
def services(): return render_template("services.html",services=SERVICES)
@app.route("/servicios/<service_slug>")
def service_detail(service_slug):
    item=next((x for x in SERVICES if x["slug"]==service_slug),None)
    if not item: abort(404)
    return render_template("service_detail.html",service=item)
@app.route("/condiciones")
def conditions(): return render_template("conditions.html")
@app.route("/precios")
def prices():
    con=db()
    rows=con.execute("SELECT * FROM category_prices WHERE active=1 ORDER BY rowid").fetchall()
    con.close()
    return render_template("prices.html",prices=rows)
@app.route("/cotizador",methods=["GET","POST"])
def quote_builder():
    con=db()
    categories=con.execute("SELECT * FROM category_prices WHERE active=1 ORDER BY rowid").fetchall()
    extras=con.execute("SELECT * FROM price_extras WHERE active=1 ORDER BY label").fetchall()
    if request.method=="POST":
        category=request.form.get("category","")
        selected=next((row for row in categories if row["slug"]==category),None)
        if not selected:
            con.close(); abort(400)
        customer=request.form.get("customer","").strip()[:100]
        style=request.form.get("style","").strip()[:40]
        if style not in STYLES: style=""
        description=request.form.get("description","").strip()[:1500]
        if not customer or not description:
            con.close()
            return render_template("quote_builder.html",categories=categories,extras=extras,error="Completá tu nombre y contanos qué necesitás."),400
        requested_ids=set(request.form.getlist("extras"))
        chosen=[dict(x) for x in extras if str(x["id"]) in requested_ids]
        base=int(selected["amount"])
        subtotal=base+sum(int(x["amount"]) for x in chosen)
        now_dt=datetime.now(timezone.utc)
        promo=con.execute("SELECT * FROM promotions WHERE active=1 AND starts_at<=? AND ends_at>=? ORDER BY id DESC LIMIT 1",(now_dt.date().isoformat(),now_dt.date().isoformat())).fetchone()
        discount=0
        promo_label=""
        if promo:
            promo_label=promo["label"]
            discount=min(subtotal,int(subtotal*promo["amount"]/100)) if promo["discount_type"]=="percent" else min(subtotal,int(promo["amount"]))
        total=subtotal-discount
        quote_id="DO-"+secrets.token_hex(12).upper()
        created=now_dt.isoformat()
        con.execute("INSERT INTO quotes(id,customer,category,style,base_amount,extras_json,total,description,status,created_at,discount_amount,promotion_label) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(quote_id,customer,category,style,base,json.dumps(chosen,ensure_ascii=False),total,description,"Pendiente",created,discount,promo_label))
        con.commit(); con.close()
        message=f"Hola DORÉ. Quiero consultar por un proyecto. Solicitud: {quote_id}. Nombre: {customer}. Categoría: {selected['label']}. Estilo: {style or 'A definir'}. Precio base: {ars(base)}. Adicionales: "+(", ".join(x["label"]+" ("+ars(x["amount"])+")" for x in chosen) if chosen else "Ninguno")+". Promoción: "+(promo_label or "Sin promoción")+". Descuento: "+ars(discount)+". Total estimado: "+ars(total)+". Descripción: "+description
        return render_template("quote_result.html",quote_id=quote_id,customer=customer,category=selected["label"],style=style,base=base,extras=chosen,subtotal=subtotal,discount=discount,promotion_label=promo_label,total=total,description=description,whatsapp_url="https://wa.me/5493874833799?text="+urlquote(message))
    con.close()
    return render_template("quote_builder.html",categories=categories,extras=extras,error=None)
@app.route("/presupuesto/<quote_id>/pdf")
def quote_pdf(quote_id):
    con=db()
    row=con.execute("SELECT * FROM quotes WHERE id=?",(quote_id,)).fetchone()
    con.close()
    if not row: abort(404)
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_RIGHT
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    except ImportError:
        return "El generador PDF todavía no está disponible. Contactá a DORÉ por WhatsApp.",503
    buffer=BytesIO()
    doc=SimpleDocTemplate(buffer,pagesize=A4,rightMargin=48,leftMargin=48,topMargin=48,bottomMargin=48)
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name="DoreGold",parent=styles["Title"],textColor=colors.HexColor("#a77b32"),fontName="Helvetica-Bold",fontSize=23,spaceAfter=5))
    styles.add(ParagraphStyle(name="DoreSmall",parent=styles["Normal"],fontSize=9,textColor=colors.HexColor("#666666"),leading=14))
    story=[Paragraph("DORÉ WEB STUDIO",styles["DoreGold"]),Paragraph("TU IDEA, NUESTRO DISEÑO, TU FUTURO.",styles["DoreSmall"]),Spacer(1,28),Paragraph("Resumen de solicitud "+row["id"],styles["Heading1"]),Spacer(1,10)]
    story.append(Paragraph("Cliente: "+escape(row["customer"]),styles["Normal"]))
    story.append(Paragraph("Categoría: "+dict((slug,label) for label,slug in CATEGORIES).get(row["category"],row["category"]),styles["Normal"]))
    story.append(Paragraph("Estilo: "+escape(row["style"] or "A definir"),styles["Normal"]))
    story.append(Spacer(1,18))
    items=[["Concepto","Importe ARS"],["Precio inicial",ars(row["base_amount"])]]
    for item in json.loads(row["extras_json"]):
        items.append([item["label"],ars(item["amount"])])
    items.append(["TOTAL ESTIMADO",ars(row["total"])])
    table=Table(items,colWidths=[330,130],hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#171820")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.4,colors.HexColor("#ded8cd")),("ALIGN",(1,0),(1,-1),"RIGHT"),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTNAME",(0,-1),(-1,-1),"Helvetica-Bold"),("BACKGROUND",(0,-1),(-1,-1),colors.HexColor("#f3ead8")),("TOPPADDING",(0,0),(-1,-1),9),("BOTTOMPADDING",(0,0),(-1,-1),9)]))
    story.extend([table,Spacer(1,20),Paragraph("Descripción del proyecto",styles["Heading2"]),Paragraph(escape(row["description"]).replace("\\n","<br/>"),styles["Normal"]),Spacer(1,20),Paragraph("Documento orientativo. No constituye una oferta contractual ni confirma disponibilidad. El alcance, las prestaciones, los plazos y el importe definitivo se acuerdan directamente con DORÉ.",styles["DoreSmall"])])
    doc.build(story)
    buffer.seek(0)
    return send_file(buffer,mimetype="application/pdf",as_attachment=True,download_name="Dore-"+row["id"]+".pdf")
@app.route("/admin/presupuestos",methods=["GET","POST"])
@admin_required
def admin_quotes():
    con=db()
    if request.method=="POST":
        status=request.form.get("status","")
        if status in ["Pendiente","En revisión","Enviado","Aceptado","Rechazado","Vencido"]:
            con.execute("UPDATE quotes SET status=? WHERE id=?",(status,request.form.get("id","")))
            con.commit()
    rows=con.execute("SELECT * FROM quotes ORDER BY created_at DESC LIMIT 100").fetchall()
    con.close()
    return render_template("admin_quotes.html",quotes=rows)
@app.route("/admin/precios",methods=["GET","POST"])
@admin_required
def admin_prices():
    con=db()
    if request.method=="POST":
        action=request.form.get("action","")
        now=datetime.now(timezone.utc).isoformat()
        if action=="toggle_category":
            con.execute("UPDATE category_prices SET active=1-active,updated_at=? WHERE slug=?",(now,request.form.get("slug","")))
        elif action=="update_base":
            slug=request.form.get("slug","")
            try: amount=int(request.form.get("amount",""))
            except ValueError: amount=-1
            current=con.execute("SELECT amount FROM category_prices WHERE slug=?",(slug,)).fetchone()
            if current and amount>=0:
                if current["amount"]!=amount:
                    con.execute("INSERT INTO price_history(category_slug,old_amount,new_amount,changed_at) VALUES(?,?,?,?)",(slug,current["amount"],amount,now))
                con.execute("UPDATE category_prices SET amount=?,updated_at=? WHERE slug=?",(amount,now,slug))
        elif action=="add_extra":
            label=request.form.get("label","").strip()[:100]
            description=request.form.get("description","").strip()[:300]
            try: amount=int(request.form.get("amount",""))
            except ValueError: amount=-1
            if label and amount>=0:
                con.execute("INSERT INTO price_extras(label,description,amount,updated_at) VALUES(?,?,?,?)",(label,description,amount,now))
        elif action=="update_extra":
            try: extra_id=int(request.form.get("id","")); amount=int(request.form.get("amount",""))
            except ValueError: extra_id=-1; amount=-1
            label=request.form.get("label","").strip()[:100]
            description=request.form.get("description","").strip()[:300]
            if extra_id>0 and amount>=0 and label:
                con.execute("UPDATE price_extras SET label=?,description=?,amount=?,updated_at=? WHERE id=?",(label,description,amount,now,extra_id))
        elif action=="toggle_extra":
            con.execute("UPDATE price_extras SET active=1-active,updated_at=? WHERE id=?",(now,request.form.get("id","")))
        elif action=="add_promotion":
            label=request.form.get("label","").strip()[:100]
            kind=request.form.get("discount_type","")
            try: amount=int(request.form.get("amount",""))
            except ValueError: amount=-1
            starts=request.form.get("starts_at",""); ends=request.form.get("ends_at","")
            valid_amount=(1<=amount<=100) if kind=="percent" else (amount>=0 if kind=="fixed" else False)
            if label and valid_amount and starts and ends and starts<=ends:
                con.execute("INSERT INTO promotions(label,discount_type,amount,starts_at,ends_at,created_at) VALUES(?,?,?,?,?,?)",(label,kind,amount,starts,ends,now))
        elif action=="toggle_promotion":
            con.execute("UPDATE promotions SET active=1-active WHERE id=?",(request.form.get("id",""),))
        con.commit()
    prices=con.execute("SELECT * FROM category_prices ORDER BY rowid").fetchall()
    extras=con.execute("SELECT * FROM price_extras ORDER BY id DESC").fetchall()
    history=con.execute("SELECT h.*,p.label FROM price_history h JOIN category_prices p ON p.slug=h.category_slug ORDER BY h.id DESC LIMIT 30").fetchall()
    promotions=con.execute("SELECT * FROM promotions ORDER BY id DESC").fetchall()
    con.close()
    return render_template("admin_prices.html",prices=prices,extras=extras,history=history,promotions=promotions)
@app.route("/contacto",methods=["GET","POST"])
def contact():
    error=None
    if request.method=="POST":
        name=request.form.get("name","").strip()[:100]
        business=request.form.get("business","").strip()[:100]
        phone=request.form.get("phone","").strip()[:40]
        email=request.form.get("email","").strip()[:120]
        project_type=request.form.get("project_type","").strip()[:80]
        description=request.form.get("description","").strip()[:2000]
        budget=request.form.get("budget","").strip()[:80]
        references=request.form.get("references","").strip()[:500]
        if not name or not description or (email and not re.match(r"^[^@\s]+@[^\s]+\.[^\s]+$",email)):
            error="Revisá tu nombre, descripción y dirección de email."
        else:
            inquiry_id="IN-"+secrets.token_hex(8).upper()
            con=db()
            con.execute("INSERT INTO inquiries(id,name,business,phone,email,project_type,description,budget,reference_links,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(inquiry_id,name,business,phone,email,project_type,description,budget,references,datetime.now(timezone.utc).isoformat()))
            con.commit(); con.close()
            return render_template("thank_you.html",inquiry_id=inquiry_id,name=name)
    return render_template("contact.html",error=error)
@app.route("/admin/consultas",methods=["GET","POST"])
@admin_required
def admin_inquiries():
    con=db()
    if request.method=="POST":
        status=request.form.get("status","")
        if status in ["Nueva","En revisión","Respondida","Convertida","Cerrada"]:
            con.execute("UPDATE inquiries SET status=? WHERE id=?",(status,request.form.get("id","")))
            con.commit()
    rows=con.execute("SELECT * FROM inquiries ORDER BY created_at DESC LIMIT 100").fetchall()
    con.close()
    return render_template("admin_inquiries.html",inquiries=rows)
@app.route("/rueda-3d")
def wheel(): return render_template("wheel.html",categories=CATEGORIES,wheel_styles=WHEEL_STYLES,wheel_images=WHEEL_IMAGES)
@app.route("/personalizador")
def configurator(): return render_template("configurator.html",categories=CATEGORIES,styles=STYLES)
@app.route("/categoria/<category>")
def category_styles(category):
    category_map=dict((slug,name) for name,slug in CATEGORIES)
    if category not in category_map: abort(404)
    category_data=DEMO_DATA[category]
    # Cada categoría usa exclusivamente sus propias fotografías.
    own_images=[category_data["hero"]]+[item["image"] for item in category_data["features"]]
    category_style_images=[own_images[i % len(own_images)] for i in range(len(STYLES))]
    return render_template("category_styles.html",category=category,category_name=category_map[category],styles=STYLES,style_descriptions=DESCRIPTIONS,style_images=category_style_images)
@app.route("/demo/<category>/<style>")
def demo(category,style):
    if category not in [s for _,s in CATEGORIES] or style not in [s.lower() for s in STYLES]: abort(404)
    name=dict((s,n) for n,s in CATEGORIES)[category]
    style_name=next(s for s in STYLES if s.lower()==style)
    demo_data=DEMO_DATA[category]
    return render_template("demo.html",category=name,category_slug=category,style=style_name,style_description=DESCRIPTIONS[style_name],demo=demo_data)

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
    urls=["","catalogo","servicios","precios","condiciones","cotizador","contacto","rueda-3d","personalizador"]
    urls.extend("servicios/"+item["slug"] for item in SERVICES)
    for _,slug in CATEGORIES:
        urls.append("categoria/"+slug)
        urls.extend("demo/"+slug+"/"+style.lower() for style in STYLES)
    xml='<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f"<url><loc>{request.url_root.rstrip('/')}/{u}</loc></url>" for u in urls)+"</urlset>"
    return make_response(xml,200,{"Content-Type":"application/xml"})
@app.errorhandler(404)
def not_found(e): return render_template("404.html"),404
@app.errorhandler(400)
def bad_request(e): return "Solicitud no válida. Recargá la página e intentá nuevamente.",400
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.environ.get("PORT",5000)))
