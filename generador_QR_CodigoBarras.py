import sys
import os
import xml.etree.ElementTree as ET
import qrcode
import barcode
from barcode.writer import ImageWriter
from PIL import Image

# Esto detecta si estamos corriendo el .py o el .exe compilado
if getattr(sys, 'frozen', False):
    # Si es el .exe, obtiene la ruta donde está guardado el ejecutable
    RUTA_BASE = os.path.dirname(sys.executable)
else:
    # Si es el .py, obtiene la ruta del script
    RUTA_BASE = os.path.dirname(os.path.abspath(__file__))

# Ahora las carpetas tienen la ruta completa y exacta
CARPETA_QR = os.path.join(RUTA_BASE, "QR")
CARPETA_BARCODE = os.path.join(RUTA_BASE, "Código Barras")
DPI = 300

def asegurar_carpetas():
    """Crea las carpetas de destino en la ubicación EXACTA del ejecutable."""
    for carpeta in [CARPETA_QR, CARPETA_BARCODE]:
        if not os.path.exists(carpeta):
            os.makedirs(carpeta)
            print(f"📁 Carpeta creada en: {carpeta}")

def mm_to_px(mm, dpi=300):
    """
    Convierte una medida de milímetros a píxeles basándose en la resolución (DPI).

    Args:
        mm (float o int): La medida en milímetros que se desea convertir.
        dpi (int, opcional): Los puntos por pulgada (resolución). Por defecto es 300.

    Returns:
        int: El valor equivalente en píxeles, redondeado a un número entero.
    """
    return int((mm / 25.4) * dpi)

def generar_qr_cuadrado(contenido, nombre_archivo, lado_mm):
    """
    Genera un código QR cuadrado y lo guarda como un archivo de imagen.

    Args:
        contenido (str): La información o URL que almacenará el QR.
        nombre_archivo (str): El nombre (y ruta) del archivo de salida (ej. 'qr.png').
        lado_mm (float o int): El tamaño exacto en milímetros que tendrá cada lado del QR impreso.
    """
    px = mm_to_px(float(lado_mm), DPI)
    qr = qrcode.QRCode(border=1)
    qr.add_data(contenido)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert('RGB')
    # Forzamos el tamaño exacto del QR
    img = img.resize((px, px), Image.Resampling.LANCZOS)
   
    # Construir la ruta: "QR/nombre_archivo.png"
    ruta_final = os.path.join(CARPETA_QR, nombre_archivo)
    img.save(ruta_final, dpi=(DPI, DPI))

def generar_barcode_ajustado(contenido, nombre_archivo):
    """
    Genera un código de barras (Code128) con márgenes reducidos para un recorte ajustado.
    
    Añade un pequeño margen inferior blanco utilizando la librería Pillow para separar 
    visualmente el código del borde de la imagen resultante.

    Args:
        contenido (str): El texto o ID numérico que se codificará en las barras.
        nombre_archivo (str): El nombre (y ruta) del archivo de salida (ej. 'barcode.png').
    """
    # Usamos Code128, que es muy versátil
    ean = barcode.get('code128', contenido, writer=ImageWriter())  
    # Configuramos los parámetros visuales internos.
    # La librería calculará el tamaño final de la imagen basándose en esto.
    opciones_diseno = {
        "module_height": 10.0,       # Altura física de las barras (en mm equivalentes)
        "quiet_zone": 1.0,           # Margen blanco lateral MÍNIMO necesario (en mm equiv.)
        "font_size": 10,             # Tamaño de la fuente 
        "text_distance": 4.0,        # Espacio entre barras y texto
        "module_width": 0.3,         # Grosor de las barras individuales
        "center_text": True,         # Centrar el texto automáticamente
        # Puedes borrar font_size, text_distance y center_text si quieres, ya que al ocultar el texto, la librería los ignorará.
        "write_text": True           # False: Para ocultar el texto 
        # NO pasamos font_path, usará la fuente por defecto del sistema/librería.
    } 

    # render() genera un objeto de imagen PIL (Pillow)
    # Este objeto YA TIENE el tamaño mínimo ajustado al contenido y opciones.
    barcode_img = ean.render(writer_options=opciones_diseno)
    
# --- AÑADIR MARGEN INFERIOR ---
    MARGEN_INFERIOR_PX = -35 # Cambia este número para más o menos espacio blanco abajo
    
    ancho_original, alto_original = barcode_img.size
    nuevo_alto = alto_original + MARGEN_INFERIOR_PX
    
    # Crear un nuevo lienzo totalmente blanco con el extra de alto
    imagen_final = Image.new('RGB', (ancho_original, nuevo_alto), 'white')
    
    # Pegar el código de barras en la parte superior (coordenadas x=0, y=0)
    imagen_final.paste(barcode_img, (0, 0))
    
    # Construir la ruta: "Código Barras/nombre_archivo.png"
    ruta_final = os.path.join(CARPETA_BARCODE, nombre_archivo)

    #Guardar la imagen final
    imagen_final.save(ruta_final, dpi=(DPI, DPI))
    print(f"✓ Barcode con margen inferior guardado como '{nombre_archivo}'.")

def procesar_xml(ruta_archivo):
    """
    Lee un archivo XML y genera los códigos QR o de barras especificados en él.

    Itera sobre las etiquetas '<etiqueta>' del XML, lee el tipo de código requerido 
    y llama a la función de generación correspondiente con sus parámetros.

    Args:
        ruta_archivo (str): La ruta al archivo XML que contiene los datos a procesar.
    """
    asegurar_carpetas()
    
    # 1. Separamos la lectura del XML en su propio bloque seguro
    try:
        tree = ET.parse(ruta_archivo)
        root = tree.getroot()
    except FileNotFoundError:
        print(f"❌ Error: El archivo XML '{ruta_archivo}' realmente no existe.")
        return # Salimos de la función si no hay XML
    except ET.ParseError as e:
        print(f"❌ Error: XML mal formado: {e}")
        return

    # 2. Procesamos las etiquetas
    for etiqueta in root.findall('etiqueta'):
        tipo = etiqueta.get('tipo')
        nodo_contenido = etiqueta.find('contenido')
        nodo_archivo = etiqueta.find('archivo')
            
        if nodo_contenido is None or nodo_archivo is None:
            print("⚠️ Saltando etiqueta: Faltan datos obligatorios.")
            continue

        contenido = nodo_contenido.text
        archivo_bruto = nodo_archivo.text
        
        # --- LIMPIEZA DEL NOMBRE ---
        # Convierte "A/26-00251.png" en "A_26-00251.png"
        archivo_limpio = limpiar_nombre_archivo(archivo_bruto)

        # 3. Bloque seguro para generar las imágenes
        try:
            if tipo == "qr":
                nodo_lado = etiqueta.find('lado_mm')
                lado = nodo_lado.text if nodo_lado is not None else 30
                generar_qr_cuadrado(contenido, archivo_limpio, lado)
                print(f"✓ QR creado con éxito: {archivo_limpio}")
                
            elif tipo == "barcode":
                generar_barcode_ajustado(contenido, archivo_limpio)
                print(f"✓ Código Barras creado con éxito: {archivo_limpio}")

        except AttributeError as e:
            print(f"❌ Error: La estructura del XML no es la esperada. Detalle: {e}")
        except OSError as e:
            print(f"❌ Error de sistema (E/S): {e}")
            print(f"Error al procesar el XML: {e}")


def limpiar_nombre_archivo(nombre):
    """Sustituye caracteres prohibidos por el sistema operativo por guiones bajos."""
    caracteres_prohibidos = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
    for char in caracteres_prohibidos:
        nombre = nombre.replace(char, '_')
    return nombre


def main():
    # 1. Verificamos si nos han pasado el archivo XML por consola
    if len(sys.argv) < 2:
        print("❌ Error: No se ha indicado el archivo XML.")
        print("Uso correcto: generador.exe ruta/al/archivo.xml")
        input("Presiona Enter para salir...") # Esto pausa la pantalla
        sys.exit(1)

    # 2. Obtenemos la ruta del XML que nos pasaron
    ruta_xml = sys.argv[1]
    
    # 3. Verificamos si el XML realmente existe
    if os.path.exists(ruta_xml):
        print(f"Procesando XML: {ruta_xml}")
        procesar_xml(ruta_xml)
        print("✅ Proceso terminado correctamente.")
    else:
        print(f"❌ Error crítico: No se encontró el archivo XML en la ruta: {ruta_xml}")
        input("Presiona Enter para salir...") # Pausa para leer el error
        sys.exit(1)

if __name__ == "__main__":
    main()
    
    
# Ejecutar la automatización
#procesar_xml('datos.xml')