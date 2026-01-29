"""
Script para consolidar múltiples archivos XML ONIX en un solo archivo ONIX 3.0.

Este script:
1. Lee todos los archivos XML de la carpeta 'Procesar'
2. Detecta si son ONIX 2.1 o 3.0
3. Convierte todo a ONIX 3.0 estándar
4. Los combina en un solo archivo XML ONIX consolidado
5. Guarda el resultado en la carpeta 'Procesados'
"""

import os
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

# Configurar encoding para Windows (solo si no está congelado por PyInstaller)
if sys.platform == 'win32' and not getattr(sys, 'frozen', False):
    try:
        import codecs
        if hasattr(sys.stdout, 'buffer'):
            sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
            sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    except:
        pass  # Ignorar si falla, no es crítico


# Namespace ONIX 3.0
ONIX_NS = "http://ns.editeur.org/onix/3.0/reference"


def es_onix_21(root):
    """
    Determina si un archivo XML es ONIX 2.1.

    Args:
        root: Elemento raíz del XML

    Returns:
        bool: True si es ONIX 2.1, False si es ONIX 3.0
    """
    # ONIX 2.1 no tiene namespace ni atributo release, o tiene DTD
    if root.tag == 'ONIXMessage' and 'release' not in root.attrib:
        return True
    if '{' not in root.tag and root.tag == 'ONIXMessage':
        return True
    return False


def limpiar_namespace(elem):
    """
    Remueve el namespace de un elemento y todos sus descendientes.

    Args:
        elem: Elemento XML
    """
    # Remover namespace del tag
    if '}' in elem.tag:
        elem.tag = elem.tag.split('}')[1]

    # Recursivamente limpiar todos los hijos
    for child in elem:
        limpiar_namespace(child)


def convertir_onix21_a_30(producto):
    """
    Convierte un elemento Product de ONIX 2.1 a estructura ONIX 3.0.

    Args:
        producto: Elemento Product en formato ONIX 2.1

    Returns:
        Elemento Product en formato ONIX 3.0
    """
    # Crear nuevo elemento Product sin namespace
    nuevo_producto = ET.Element('Product')

    # Mapeo directo de elementos que no cambian entre versiones
    elementos_directos = [
        'RecordReference',
        'NotificationType',
        'ProductIdentifier',
        'RelatedProduct'
    ]

    # Copiar elementos directos
    for elem_name in elementos_directos:
        elementos = producto.findall(elem_name)
        for elem in elementos:
            nuevo_elemento = ET.Element(elem_name)
            copiar_elemento_recursivo(elem, nuevo_elemento)
            nuevo_producto.append(nuevo_elemento)

    # Crear DescriptiveDetail (agrupa varios elementos de ONIX 2.1)
    descriptive_detail = crear_descriptive_detail(producto)
    if descriptive_detail is not None:
        nuevo_producto.append(descriptive_detail)

    # Crear CollateralDetail
    collateral_detail = crear_collateral_detail(producto)
    if collateral_detail is not None:
        nuevo_producto.append(collateral_detail)

    # Crear PublishingDetail
    publishing_detail = crear_publishing_detail(producto)
    if publishing_detail is not None:
        nuevo_producto.append(publishing_detail)

    # Crear ProductSupply (de SupplyDetail en 2.1)
    product_supply = crear_product_supply(producto)
    if product_supply is not None:
        nuevo_producto.append(product_supply)

    return nuevo_producto


def copiar_elemento_recursivo(origen, destino):
    """
    Copia recursivamente el contenido de un elemento a otro.
    """
    destino.text = origen.text
    destino.tail = origen.tail
    destino.attrib.update(origen.attrib)

    for child in origen:
        nuevo_child = ET.Element(child.tag.split('}')[-1] if '}' in child.tag else child.tag)
        copiar_elemento_recursivo(child, nuevo_child)
        destino.append(nuevo_child)


def crear_descriptive_detail(producto):
    """
    Crea el elemento DescriptiveDetail para ONIX 3.0 desde elementos de ONIX 2.1.
    """
    descriptive_detail = ET.Element('DescriptiveDetail')
    tiene_contenido = False

    # ProductComposition (nuevo en 3.0, default 00)
    elem = ET.SubElement(descriptive_detail, 'ProductComposition')
    elem.text = '00'
    tiene_contenido = True

    # ProductForm
    pf = producto.find('ProductForm')
    if pf is not None:
        nuevo_pf = ET.SubElement(descriptive_detail, 'ProductForm')
        nuevo_pf.text = pf.text
        tiene_contenido = True

    # ProductFormDetail
    pfd = producto.find('ProductFormDetail')
    if pfd is not None:
        nuevo_pfd = ET.SubElement(descriptive_detail, 'ProductFormDetail')
        nuevo_pfd.text = pfd.text
        tiene_contenido = True

    # EpubType -> ProductFormDetail en 3.0
    et = producto.find('EpubType')
    if et is not None and et.text and et.text != '000':
        pfd = ET.SubElement(descriptive_detail, 'ProductFormDetail')
        pfd.text = 'E' + et.text
        tiene_contenido = True

    # Collection
    for collection in producto.findall('Collection'):
        nuevo_col = ET.SubElement(descriptive_detail, 'Collection')
        copiar_elemento_recursivo(collection, nuevo_col)
        tiene_contenido = True

    # Title -> TitleDetail en 3.0
    titulo = producto.find('Title')
    if titulo is not None:
        title_detail = ET.SubElement(descriptive_detail, 'TitleDetail')
        tt = titulo.find('TitleType')
        if tt is not None:
            nuevo_tt = ET.SubElement(title_detail, 'TitleType')
            nuevo_tt.text = tt.text

        title_element = ET.SubElement(title_detail, 'TitleElement')
        tel = ET.SubElement(title_element, 'TitleElementLevel')
        tel.text = '01'

        title_text = titulo.find('TitleText')
        if title_text is not None:
            nuevo_title = ET.SubElement(title_element, 'TitleText')
            nuevo_title.text = title_text.text

        subtitle = titulo.find('Subtitle')
        if subtitle is not None:
            nuevo_subtitle = ET.SubElement(title_element, 'Subtitle')
            nuevo_subtitle.text = subtitle.text

        tiene_contenido = True

    # Contributor
    for contributor in producto.findall('Contributor'):
        nuevo_contrib = ET.SubElement(descriptive_detail, 'Contributor')
        copiar_elemento_recursivo(contributor, nuevo_contrib)
        tiene_contenido = True

    # Language
    for language in producto.findall('Language'):
        nuevo_lang = ET.SubElement(descriptive_detail, 'Language')
        copiar_elemento_recursivo(language, nuevo_lang)
        tiene_contenido = True

    # NumberOfPages -> Extent en 3.0
    nop = producto.find('NumberOfPages')
    if nop is not None:
        extent = ET.SubElement(descriptive_detail, 'Extent')
        et = ET.SubElement(extent, 'ExtentType')
        et.text = '00'  # Main content page count
        ev = ET.SubElement(extent, 'ExtentValue')
        ev.text = nop.text
        eu = ET.SubElement(extent, 'ExtentUnit')
        eu.text = '03'  # Pages
        tiene_contenido = True

    # Subject
    for subject in producto.findall('Subject'):
        nuevo_subj = ET.SubElement(descriptive_detail, 'Subject')
        copiar_elemento_recursivo(subject, nuevo_subj)
        tiene_contenido = True

    # Audience
    for audience in producto.findall('Audience'):
        nuevo_aud = ET.SubElement(descriptive_detail, 'Audience')
        copiar_elemento_recursivo(audience, nuevo_aud)
        tiene_contenido = True

    return descriptive_detail if tiene_contenido else None


def crear_collateral_detail(producto):
    """
    Crea el elemento CollateralDetail para ONIX 3.0.
    """
    collateral_detail = ET.Element('CollateralDetail')
    tiene_contenido = False

    # OtherText -> TextContent en 3.0
    for other_text in producto.findall('OtherText'):
        text_content = ET.SubElement(collateral_detail, 'TextContent')

        ttc = other_text.find('TextTypeCode')
        if ttc is not None:
            tt = ET.SubElement(text_content, 'TextType')
            tt.text = ttc.text

        ca = ET.SubElement(text_content, 'ContentAudience')
        ca.text = '00'

        text_elem = other_text.find('Text')
        if text_elem is not None:
            nuevo_text = ET.SubElement(text_content, 'Text')
            nuevo_text.text = text_elem.text
            if 'textformat' in text_elem.attrib:
                nuevo_text.set('textformat', text_elem.attrib['textformat'])

        tiene_contenido = True

    return collateral_detail if tiene_contenido else None


def crear_publishing_detail(producto):
    """
    Crea el elemento PublishingDetail para ONIX 3.0.
    """
    publishing_detail = ET.Element('PublishingDetail')
    tiene_contenido = False

    # Imprint
    imprint_name = producto.find('ImprintName')
    if imprint_name is not None:
        imprint = ET.SubElement(publishing_detail, 'Imprint')
        nombre = ET.SubElement(imprint, 'ImprintName')
        nombre.text = imprint_name.text
        tiene_contenido = True

    # Publisher
    for publisher in producto.findall('Publisher'):
        nuevo_pub = ET.SubElement(publishing_detail, 'Publisher')
        copiar_elemento_recursivo(publisher, nuevo_pub)
        tiene_contenido = True

    # CityOfPublication
    cop = producto.find('CityOfPublication')
    if cop is not None:
        nuevo_cop = ET.SubElement(publishing_detail, 'CityOfPublication')
        nuevo_cop.text = cop.text
        tiene_contenido = True

    # CountryOfPublication
    country = producto.find('CountryOfPublication')
    if country is not None:
        nuevo_country = ET.SubElement(publishing_detail, 'CountryOfPublication')
        nuevo_country.text = country.text
        tiene_contenido = True

    # PublishingStatus
    ps = producto.find('PublishingStatus')
    if ps is not None:
        nuevo_ps = ET.SubElement(publishing_detail, 'PublishingStatus')
        nuevo_ps.text = ps.text
        tiene_contenido = True

    # PublicationDate -> PublishingDate en 3.0
    pub_date = producto.find('PublicationDate')
    if pub_date is not None:
        publishing_date = ET.SubElement(publishing_detail, 'PublishingDate')
        pdr = ET.SubElement(publishing_date, 'PublishingDateRole')
        pdr.text = '01'  # Publication date
        date_elem = ET.SubElement(publishing_date, 'Date')
        date_elem.text = pub_date.text
        tiene_contenido = True

    # SalesRights
    for sales_rights in producto.findall('SalesRights'):
        nuevo_sr = ET.SubElement(publishing_detail, 'SalesRights')
        copiar_elemento_recursivo(sales_rights, nuevo_sr)
        tiene_contenido = True

    return publishing_detail if tiene_contenido else None


def crear_product_supply(producto):
    """
    Crea el elemento ProductSupply para ONIX 3.0 desde SupplyDetail de 2.1.
    """
    supply_detail_21 = producto.find('SupplyDetail')
    if supply_detail_21 is None:
        return None

    product_supply = ET.Element('ProductSupply')
    supply_detail = ET.SubElement(product_supply, 'SupplyDetail')

    # Supplier
    supplier_name = supply_detail_21.find('SupplierName')
    if supplier_name is not None:
        supplier = ET.SubElement(supply_detail, 'Supplier')
        sr = ET.SubElement(supplier, 'SupplierRole')
        sr.text = '01'
        sn = ET.SubElement(supplier, 'SupplierName')
        sn.text = supplier_name.text

    # ProductAvailability (de AvailabilityCode en 2.1)
    avail_code = supply_detail_21.find('AvailabilityCode')
    prod_avail = supply_detail_21.find('ProductAvailability')

    if prod_avail is not None:
        pa = ET.SubElement(supply_detail, 'ProductAvailability')
        pa.text = prod_avail.text
    elif avail_code is not None:
        # Convertir código de disponibilidad 2.1 a 3.0
        pa = ET.SubElement(supply_detail, 'ProductAvailability')
        if avail_code.text == 'IP':
            pa.text = '20'  # Available
        else:
            pa.text = avail_code.text

    # OnSaleDate -> SupplyDate
    on_sale = supply_detail_21.find('OnSaleDate')
    if on_sale is not None:
        supply_date = ET.SubElement(supply_detail, 'SupplyDate')
        sdr = ET.SubElement(supply_date, 'SupplyDateRole')
        sdr.text = '08'  # Expected availability date
        date_elem = ET.SubElement(supply_date, 'Date')
        date_elem.text = on_sale.text

    # Price
    for price in supply_detail_21.findall('Price'):
        nuevo_price = ET.SubElement(supply_detail, 'Price')
        copiar_elemento_recursivo(price, nuevo_price)

    return product_supply


def consolidar_archivos_xml(carpeta_origen="Procesar", carpeta_destino="Procesados"):
    """
    Consolida todos los archivos XML ONIX de la carpeta origen en un solo archivo ONIX 3.0.

    Args:
        carpeta_origen: Carpeta donde están los archivos XML a procesar
        carpeta_destino: Carpeta donde se guardará el archivo consolidado
    """

    # Crear rutas absolutas (funciona tanto para script como para .exe)
    if getattr(sys, 'frozen', False):
        # Si está empaquetado con PyInstaller, usar la ubicación del .exe
        script_dir = Path(sys.executable).parent
    else:
        # Si es un script normal
        script_dir = Path(__file__).parent

    ruta_origen = script_dir / carpeta_origen
    ruta_destino = script_dir / carpeta_destino

    # Verificar que existe la carpeta origen
    if not ruta_origen.exists():
        print(f"❌ Error: La carpeta '{carpeta_origen}' no existe")
        return

    # Crear carpeta destino si no existe
    ruta_destino.mkdir(exist_ok=True)

    # Obtener lista de archivos XML
    archivos_xml = list(ruta_origen.glob("*.xml"))

    if not archivos_xml:
        print(f"⚠️  No se encontraron archivos XML en la carpeta '{carpeta_origen}'")
        return

    print(f"📁 Encontrados {len(archivos_xml)} archivos XML")
    print("-" * 60)

    # Lista para almacenar todos los elementos Product
    todos_los_productos = []
    archivos_onix21 = 0
    archivos_onix30 = 0

    # Procesar cada archivo
    for archivo in archivos_xml:
        try:
            print(f"📖 Procesando: {archivo.name}")

            # Parsear el XML
            tree = ET.parse(archivo)
            root = tree.getroot()

            # Determinar versión ONIX
            es_21 = es_onix_21(root)

            if es_21:
                archivos_onix21 += 1
                print(f"   📌 Versión: ONIX 2.1")
            else:
                archivos_onix30 += 1
                print(f"   📌 Versión: ONIX 3.0")

            # Buscar todos los elementos Product
            productos = root.findall('.//Product') + root.findall('.//{*}Product')

            if productos:
                print(f"   ✓ Encontrados {len(productos)} producto(s)")

                for producto in productos:
                    if es_21:
                        # Convertir de ONIX 2.1 a 3.0
                        producto_convertido = convertir_onix21_a_30(producto)
                        todos_los_productos.append(producto_convertido)
                    else:
                        # Ya es ONIX 3.0, limpiar namespace
                        limpiar_namespace(producto)
                        todos_los_productos.append(producto)
            else:
                print(f"   ⚠️  No se encontraron productos en este archivo")

        except ET.ParseError as e:
            print(f"   ❌ Error al parsear {archivo.name}: {e}")
        except Exception as e:
            print(f"   ❌ Error inesperado con {archivo.name}: {e}")

    if not todos_los_productos:
        print("\n❌ No se encontraron productos para consolidar")
        return

    print("-" * 60)
    print(f"📦 Total de productos consolidados: {len(todos_los_productos)}")
    print(f"   • Archivos ONIX 2.1: {archivos_onix21}")
    print(f"   • Archivos ONIX 3.0: {archivos_onix30}")

    # Crear el archivo XML consolidado
    crear_archivo_consolidado(todos_los_productos, ruta_destino, len(archivos_xml))


def crear_archivo_consolidado(productos, ruta_destino, num_archivos):
    """
    Crea el archivo XML consolidado con todos los productos en formato ONIX 3.0.

    Args:
        productos: Lista de elementos Product
        ruta_destino: Ruta donde guardar el archivo
        num_archivos: Número de archivos procesados
    """

    # Crear estructura ONIX 3.0 SIN namespace
    root = ET.Element('ONIXMessage')
    root.set('release', '3.0')

    # Crear Header
    header = ET.SubElement(root, 'Header')

    sender = ET.SubElement(header, 'Sender')
    sender_name = ET.SubElement(sender, 'SenderName')
    sender_name.text = 'Consolidador XML'

    sent_datetime = ET.SubElement(header, 'SentDateTime')
    sent_datetime.text = datetime.now().strftime('%Y%m%dT%H%M%S')

    # Agregar todos los productos
    for producto in productos:
        root.append(producto)

    # Crear el árbol XML
    tree = ET.ElementTree(root)

    # Nombre del archivo consolidado
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    nombre_archivo = f"consolidado_{timestamp}.xml"
    ruta_completa = ruta_destino / nombre_archivo

    # Guardar con formato legible
    ET.indent(tree, space='    ')
    tree.write(ruta_completa, encoding='utf-8', xml_declaration=True)

    print(f"\n✅ Archivo consolidado creado exitosamente:")
    print(f"   📄 {nombre_archivo}")
    print(f"   📍 {ruta_completa}")
    print(f"\n📊 Resumen:")
    print(f"   • Archivos procesados: {num_archivos}")
    print(f"   • Productos consolidados: {len(productos)}")
    print(f"   • Formato de salida: ONIX 3.0 (sin namespace)")


if __name__ == "__main__":
    print("=" * 60)
    print("🔄 CONSOLIDADOR DE ARCHIVOS XML ONIX")
    print("=" * 60)
    print()

    consolidar_archivos_xml()

    print("\n" + "=" * 60)
    print("✨ Proceso completado")
    print("=" * 60)
