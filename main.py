import json
import argparse
from core import responder, cotizar_pedido, texto_cotizacion

def main():
    parser=argparse.ArgumentParser(description='NovaTech Perú')
    parser.add_argument('--demo',action='store_true',help='Cotización local sin API')
    args=parser.parse_args()
    if args.demo:
        print(texto_cotizacion(cotizar_pedido([{'sku':'NT02','cantidad':1},{'sku':'NT07','cantidad':1}],'delivery')))
        return
    historial=[]
    print('NovaTech Perú | Asistente comercial. Escribe exit para salir.')
    while True:
        try:
            mensaje=input('\nTú: ')
            if mensaje.strip().lower()=='exit': break
            respuesta,metricas=responder(mensaje,historial)
            print('\nNova:',respuesta)
            print('Métricas:',json.dumps(metricas,ensure_ascii=False))
        except (EOFError,KeyboardInterrupt): break
        except ValueError as exc: print(exc)
        except Exception: print('No se pudo consultar el servicio. Verifica la clave, el modelo y la conexión.')

if __name__=='__main__': main()
