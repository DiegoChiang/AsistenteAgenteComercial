"""Lógica comercial y orquestación conversacional de NovaTech."""
import csv
import json
import os
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from time import perf_counter
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
MODEL = os.getenv('OPENAI_MODEL', 'gpt-4.1-2025-04-14')
MAX_TURNS = 8
MAX_TOOL_ROUNDS = 4

def catalogo():
    with (ROOT / 'productos.csv').open(encoding='utf-8', newline='') as f:
        return [dict(r, Stock=int(r['Stock'])) for r in csv.DictReader(f, delimiter=';')]

def money(x):
    return f'{x:.2f}'

def buscar_productos(categoria='', presupuesto=None):
    if not isinstance(categoria, str):
        raise ValueError('Categoría inválida.')
    limite = None
    if presupuesto is not None:
        if isinstance(presupuesto, bool):
            raise ValueError('Presupuesto inválido.')
        try:
            limite = Decimal(str(presupuesto))
        except InvalidOperation:
            raise ValueError('Presupuesto inválido.')
        if not limite.is_finite() or limite <= 0:
            raise ValueError('El presupuesto debe ser positivo.')
    filas = [r for r in catalogo() if r['Stock'] > 0 and (not categoria or r['Categoria'].casefold() == categoria.strip().casefold()) and (limite is None or Decimal(r['Precio_PEN']) <= limite)]
    return {'productos': sorted(filas, key=lambda r: (-r['Stock'], Decimal(r['Precio_PEN']), r['SKU']))}

def cotizar_pedido(items, entrega):
    if entrega not in ('recojo', 'delivery'):
        raise ValueError('Selecciona recojo o delivery en Lima Metropolitana.')
    if not isinstance(items, list) or not 1 <= len(items) <= 12:
        raise ValueError('Indica entre 1 y 12 líneas de productos.')
    productos = {r['SKU']: r for r in catalogo()}
    cantidades = {}
    for item in items:
        if not isinstance(item, dict) or not isinstance(item.get('sku'), str):
            raise ValueError('SKU inválido.')
        sku = item['sku'].strip().upper()
        cantidad = item.get('cantidad')
        if sku not in productos:
            raise ValueError(f'SKU inexistente: {sku[:20]}')
        if type(cantidad) is not int or cantidad <= 0:
            raise ValueError('Las cantidades deben ser enteros positivos.')
        cantidades[sku] = cantidades.get(sku, 0) + cantidad
    lineas, subtotal = [], Decimal('0')
    for sku, cantidad in cantidades.items():
        p = productos[sku]
        if cantidad > p['Stock']:
            raise ValueError(f'{sku}: stock disponible {p["Stock"]}; solicitado {cantidad}.')
        precio = Decimal(p['Precio_PEN']); importe = precio * cantidad
        subtotal += importe
        lineas.append({'sku': sku, 'producto': p['Producto'], 'cantidad': cantidad, 'precio': money(precio), 'importe': money(importe)})
    envio = Decimal('15') if entrega == 'delivery' and subtotal < 500 else Decimal('0')
    return {'items': lineas, 'entrega': entrega, 'subtotal': money(subtotal), 'delivery': money(envio), 'total': money(subtotal + envio), 'estado': 'cotización informativa, sin reserva ni pago'}

def texto_catalogo(resultado):
    if 'error' in resultado:
        return 'No se pudo consultar el catálogo: '+resultado['error']
    filas=resultado['productos']
    if not filas:
        return 'No hay productos disponibles con esos filtros. ¿Deseas ampliar el presupuesto o cambiar de categoría?'
    lineas=['**Productos disponibles (catálogo de demostración)**']
    for p in filas:
        lineas.append(f"- {p['SKU']} · {p['Producto']} — S/ {p['Precio_PEN']} | stock: {p['Stock']} | {p['Uso']}")
    lineas.append('¿Cuál prefieres y cuántas unidades necesitas?')
    return '\n\n'.join(lineas)

def texto_cotizacion(q):
    lineas = ['**Cotización informativa**']
    for i in q['items']:
        lineas.append(f"- {i['sku']} · {i['producto']} × {i['cantidad']}: S/ {i['importe']}")
    lineas += [f"Subtotal: S/ {q['subtotal']}", f"Entrega ({q['entrega']}): S/ {q['delivery']}", f"**Total: S/ {q['total']}**", 'Cotización de demostración; no reserva stock ni confirma compras o pagos.']
    return '\n\n'.join(lineas)

TOOLS = [
 {'type':'function','function':{'name':'buscar_productos','description':'Consulta catálogo disponible por categoría exacta y presupuesto unitario opcional. Categorías: Mini PC, Laptop, Monitor, Accesorio, Almacenamiento. Usa cadena vacía para todas.','parameters':{'type':'object','properties':{'categoria':{'type':'string'},'presupuesto':{'type':['number','null']}},'required':['categoria','presupuesto'],'additionalProperties':False},'strict':True}},
 {'type':'function','function':{'name':'cotizar_pedido','description':'Valida stock y calcula una cotización con SKU, cantidades y modalidad confirmados por el usuario.','parameters':{'type':'object','properties':{'items':{'type':'array','items':{'type':'object','properties':{'sku':{'type':'string'},'cantidad':{'type':'integer'}},'required':['sku','cantidad'],'additionalProperties':False}},'entrega':{'type':'string','enum':['recojo','delivery']}},'required':['items','entrega'],'additionalProperties':False},'strict':True}}
]

def contexto_inicial():
    reglas = (ROOT / 'reglas.txt').read_text(encoding='utf-8')
    # Solo datos de referencia mínimos; precios y stock se consultan con herramientas.
    fichas = [{k:r[k] for k in ('SKU','Categoria','Producto','Uso')} for r in catalogo()]
    return [{'role':'system','content':reglas+'\nCATÁLOGO DE REFERENCIA (JSON):\n'+json.dumps(fichas, ensure_ascii=False)}]

def validar_entrada(texto):
    if not isinstance(texto,str) or not texto.strip() or len(texto)>2000:
        raise ValueError('Escribe una consulta de entre 1 y 2000 caracteres.')
    # Barrera básica, no garantía contra toda inyección o dato personal.
    if re.search(r'\b\d{8,}\b|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}', texto):
        raise ValueError('No compartas documentos, cuentas, teléfonos ni correos en esta demostración.')
    return texto.strip()

def ejecutar_herramienta(nombre, argumentos):
    try:
        args = json.loads(argumentos)
        if not isinstance(args, dict):
            raise ValueError('Argumentos inválidos.')
        if nombre == 'buscar_productos':
            return buscar_productos(**args)
        if nombre == 'cotizar_pedido':
            return cotizar_pedido(**args)
        raise ValueError('Herramienta no autorizada.')
    except (ValueError, TypeError, InvalidOperation) as exc:
        return {'error': str(exc)}

def validar_salida(texto):
    if not isinstance(texto, str) or not texto.strip() or len(texto)>5000:
        return 'No pude generar una respuesta válida. Intenta reformular tu consulta.'
    if re.search(r'\b(?:sk-[\w-]{12,}|\d{8,})\b', texto):
        return 'No puedo mostrar credenciales ni datos sensibles. Reformula tu consulta.'
    if re.search(r'\b(?:pago confirmado|pedido registrado|stock reservado|compra confirmada)\b',texto,re.I):
        return 'Solo genero cotizaciones informativas; no registro pedidos, reservas ni pagos.'
    return texto.strip()

def responder(texto, historial, cliente=None):
    """Devuelve respuesta y métricas sin guardar mensajes ni credenciales en logs."""
    inicio = perf_counter(); texto = validar_entrada(texto)
    if cliente is None:
        from openai import OpenAI
        cliente = OpenAI(timeout=30, max_retries=1)
    base = contexto_inicial()
    mensajes = base + list(historial[-2*MAX_TURNS:]) + [{'role':'user','content':texto}]
    llamadas = tokens_in = tokens_out = 0; nombres=[]; resultado_final=None
    for _ in range(MAX_TOOL_ROUNDS):
        r = cliente.chat.completions.create(model=MODEL, messages=mensajes, tools=TOOLS, temperature=0.2, max_completion_tokens=800, parallel_tool_calls=False)
        llamadas += 1
        uso = getattr(r,'usage',None)
        tokens_in += getattr(uso,'prompt_tokens',0) or 0
        tokens_out += getattr(uso,'completion_tokens',0) or 0
        m = r.choices[0].message
        if not m.tool_calls:
            # Los resultados de catálogo y cotización se presentan desde Python.
            if resultado_final is not None:
                respuesta = resultado_final
            else:
                respuesta = validar_salida(m.content)
                # Los importes o stock fuera de una cotización no se presentan sin evidencia.
                if re.search(r'S\s*/\s*\d|\d[\d.,]*\s+soles\b|\bstock\s*[:=]?\s*\d', respuesta,re.I) :
                    respuesta = 'Para darte precios o disponibilidad necesito consultar el catálogo. Indica el tipo de producto que buscas.'
            break
        mensajes.append({'role':'assistant','content':m.content,'tool_calls':[{'id':t.id,'type':'function','function':{'name':t.function.name,'arguments':t.function.arguments}} for t in m.tool_calls]})
        for t in m.tool_calls:
            nombre=t.function.name; nombres.append(nombre)
            resultado=ejecutar_herramienta(nombre,t.function.arguments)
            if nombre=='buscar_productos' and 'cotizar_pedido' not in nombres:
                resultado_final = texto_catalogo(resultado)
            if nombre=='cotizar_pedido':
                resultado_final = ('No se pudo cotizar: '+resultado['error']) if 'error' in resultado else texto_cotizacion(resultado)
            mensajes.append({'role':'tool','tool_call_id':t.id,'content':json.dumps(resultado,ensure_ascii=False)})
    else:
        respuesta=resultado_final or 'No pude completar la consulta. Intenta con una solicitud más específica.'
    historial.extend([{'role':'user','content':texto},{'role':'assistant','content':respuesta}]); del historial[:-2*MAX_TURNS]
    return respuesta, {'fecha_utc':datetime.now(timezone.utc).isoformat(),'modelo':MODEL,'llamadas':llamadas,'herramientas':nombres,'tokens_entrada':tokens_in,'tokens_salida':tokens_out,'latencia_ms':round((perf_counter()-inicio)*1000)}
