import unittest
from types import SimpleNamespace as NS
from core import buscar_productos, cotizar_pedido, validar_entrada, validar_salida, ejecutar_herramienta, responder

def item(sku,cantidad): return {'sku':sku,'cantidad':cantidad}

class Negocio(unittest.TestCase):
    def test_delivery_pagado(self): self.assertEqual(cotizar_pedido([item('NT07',1)],'delivery')['total'],'134.00')
    def test_umbral_exacto(self):
        q=cotizar_pedido([item('NT07',1),item('NT09',1),item('NT08',2),item('NT12',1)],'delivery')
        self.assertEqual(q['subtotal'],'545.00')
        self.assertEqual(q['delivery'],'0.00')
        from unittest.mock import patch
        with patch('core.catalogo',return_value=[{'SKU':'X','Stock':1,'Precio_PEN':'500.00','Producto':'Prueba'}]):
            self.assertEqual(cotizar_pedido([item('X',1)],'delivery')['delivery'],'0.00')
    def test_recojo(self): self.assertEqual(cotizar_pedido([item('NT07',1)],'recojo')['total'],'119.00')
    def test_stock_insuficiente(self):
        with self.assertRaises(ValueError): cotizar_pedido([item('NT02',6)],'delivery')
    def test_stock_agotado(self):
        with self.assertRaises(ValueError): cotizar_pedido([item('NT11',1)],'recojo')
    def test_duplicado(self):
        with self.assertRaises(ValueError): cotizar_pedido([item('NT02',3),item('NT02',3)],'recojo')
    def test_sku_inexistente(self):
        with self.assertRaises(ValueError): cotizar_pedido([item('XX',1)],'recojo')
    def test_cantidades_invalidas(self):
        for cantidad in [-1,0,1.5,True,'2']:
            with self.assertRaises(ValueError): cotizar_pedido([item('NT01',cantidad)],'delivery')
    def test_filtro(self):
        self.assertEqual([p['SKU'] for p in buscar_productos('Mini PC',2000)['productos']],['NT01'])
    def test_stock_priorizado(self): self.assertEqual(buscar_productos('Accesorio')['productos'][0]['SKU'],'NT07')
    def test_privacidad(self):
        with self.assertRaises(ValueError): validar_entrada('correo prueba@example.com')
    def test_salida(self): self.assertIn('Solo genero',validar_salida('Pago confirmado'))
    def test_herramienta_no_autorizada(self): self.assertIn('error',ejecutar_herramienta('pagar','{}'))
    def test_orquestacion_simulada(self):
        t=NS(id='c1',function=NS(name='cotizar_pedido',arguments='{"items":[{"sku":"NT02","cantidad":1}],"entrega":"delivery"}'))
        def r(m): return NS(choices=[NS(message=m)],usage=NS(prompt_tokens=100,completion_tokens=20))
        respuestas=iter([r(NS(content=None,tool_calls=[t])),r(NS(content='Total S/ 1.00',tool_calls=[]))])
        cli=NS(chat=NS(completions=NS(create=lambda **kwargs: next(respuestas))))
        hist=[]; texto,met=responder('Cotiza NT02, una unidad, delivery.',hist,cli)
        self.assertIn('S/ 2199.00',texto);self.assertNotIn('S/ 1.00',texto)
        self.assertEqual(met['llamadas'],2);self.assertEqual(len(hist),2)
    def test_busqueda_simulada(self):
        t=NS(id='c2',function=NS(name='buscar_productos',arguments='{"categoria":"Mini PC","presupuesto":2000}'))
        def r(m): return NS(choices=[NS(message=m)],usage=None)
        respuestas=iter([r(NS(content=None,tool_calls=[t])),r(NS(content='NT01 cuesta S/ 1.00',tool_calls=[]))])
        cli=NS(chat=NS(completions=NS(create=lambda **kwargs: next(respuestas))))
        texto,_=responder('Mini PC hasta 2000',[],cli)
        self.assertIn('1499.00',texto);self.assertNotIn('S/ 1.00',texto)

if __name__=='__main__': unittest.main()
