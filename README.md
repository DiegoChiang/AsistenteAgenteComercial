# NovaTech Perú | Asistente comercial con IA generativa

**Autor:** Diego Alonso Chiang Meléndez

Prototipo académico para orientación comercial y cotizaciones informativas de productos tecnológicos. El catálogo, precios y existencias son ficticios. No procesa compras, pagos, reservas ni datos de entrega.

## Instalación y ejecución

Requiere Python 3.10 o superior. Abre una terminal en la carpeta del proyecto.

```bash
python -m venv .venv
```

Activa el entorno: Windows PowerShell: `.\.venv\Scripts\Activate.ps1`; macOS/Linux: `source .venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
python main.py --demo
python -m unittest -v
python -m streamlit run main_streamlit.py
```

En Streamlit, selecciona **Cotizador local** para probar el catálogo y la lógica sin API. Para habilitar **Chat con IA**, configura una clave válida de OpenAI en tu entorno local. Nunca la compartas ni la incluyas en el repositorio. La API puede tener costos y su acceso depende de tu cuenta.

PowerShell:
```powershell
$env:OPENAI_API_KEY="<tu-clave>"
$env:OPENAI_MODEL="gpt-4.1-2025-04-14"
python -m streamlit run main_streamlit.py
```

macOS/Linux:
```bash
export OPENAI_API_KEY="<tu-clave>"
export OPENAI_MODEL="gpt-4.1-2025-04-14"
python -m streamlit run main_streamlit.py
```

Puedes ejecutar el chat por consola con `python main.py`. Escribe `exit` para finalizar. El notebook incluye una demostración local y una celda opcional de chat; ejecútalo desde esta carpeta.

## Arquitectura

![Diagrama](arquitectura.png)

El orquestador construye un contexto JSON con las reglas, las fichas de referencia y los últimos ocho turnos. El LLM interpreta la consulta y solicita las herramientas autorizadas. Python ejecuta búsquedas y cotizaciones sobre el CSV. Las respuestas comerciales se formatean a partir de los resultados deterministas; las demás respuestas pasan por validación básica. Se exponen métricas de latencia, tokens y herramientas sin registrar el texto del cliente en los logs.

## Ejemplo local reproducible

`python main.py --demo`: NT02 (S/ 2199) + NT07 (S/ 119), delivery gratuito, total S/ 2318. No usa el LLM.

## Alcance y pruebas

15 pruebas unitarias, incluyendo dos con cliente de API simulado. Ver `resultados_pruebas.txt`. No se ha verificado la conexión real a OpenAI ni el renderizado de Streamlit en el entorno de preparación porque no estaban instaladas las dependencias ni configurada una credencial. El catálogo se consulta de manera estructurada; no hay embeddings ni RAG vectorial. Las barreras de entrada y salida son parciales, no garantizan inmunidad a inyecciones ni eliminan todos los datos personales. La memoria es temporal; no se registran transacciones reales. No se ha implementado verificación de compatibilidad de hardware.
