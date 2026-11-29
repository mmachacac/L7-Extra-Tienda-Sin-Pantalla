"""PARTE 1 — Las seis consultas del ORM. Son la única «puerta» a los datos: las usan la CLI (Parte 2)
y el servidor MCP (Parte 3), así que lo que devuelvan aquí es lo que verá una persona, un script o un agente.

Reglas:
- Todo con el ORM: filter, exclude, Q, F, annotate, aggregate, select_related… Nada de recorrer tablas
  enteras en Python para filtrar o sumar, y nada de SQL a mano.
- Devuelvan datos simples (listas, diccionarios, números, Decimal): no QuerySets ni objetos del modelo.
- Los importes son Decimal: no los conviertan a float.

Comprueben su avance con: python manage.py duelo
Los datos son fijos (`python manage.py cargar_datos`), así que cada pregunta tiene una respuesta conocida.
"""

from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum  # noqa: F401  (los van a necesitar)

from tienda.models import Cliente, LineaPedido, Pedido, Producto  # noqa: F401


def productos_por_categoria(nombre):
    """Productos de la categoría `nombre`, ordenados por nombre.

    El nombre de la categoría NO distingue mayúsculas: «gaseosas» y «Gaseosas» dan lo mismo.
    Devuelve [{'nombre', 'precio', 'stock', 'descripcion'}, ...]; lista vacía si la categoría no existe.
    """
    productos = Producto.objects.filter(categoria__nombre__iexact=nombre).order_by('nombre')
    return list(productos.values('nombre', 'precio', 'stock', 'descripcion'))


def buscar_productos(texto):
    """Nombres de los productos cuyo nombre O descripción contienen `texto` (sin distinguir mayúsculas),
    ordenados. Pista: una condición O entre dos campos se escribe con objetos Q.
    """
    coincidencias = Q(nombre__icontains=texto) | Q(descripcion__icontains=texto)
    productos = Producto.objects.filter(coincidencias).order_by('nombre')
    return list(productos.values_list('nombre', flat=True))


def stock_bajo(umbral=5):
    """Productos con stock menor o igual a `umbral`, del que menos tiene al que más (y por nombre si empatan).
    Devuelve [{'nombre', 'stock'}, ...].
    """
    productos = Producto.objects.filter(stock__lte=umbral).order_by('stock', 'nombre')
    return list(productos.values('nombre', 'stock'))


def ventas_por_categoria():
    """Importe vendido por categoría, contando SOLO los pedidos pagados, de mayor a menor.

    El importe de una línea es cantidad × precio_unitario (el precio al momento de la venta, no el actual).
    Devuelve [{'categoria', 'total'}, ...] con `total` en Decimal.
    Pista: values() para agrupar, annotate(Sum(...)) para sumar y F() para multiplicar dos campos.
    """
    importe = F('cantidad') * F('precio_unitario')
    ventas = (
        LineaPedido.objects.filter(pedido__estado=Pedido.PAGADO)
        .values(categoria=F('producto__categoria__nombre'))
        .annotate(total=Sum(importe))
        .order_by('-total')
    )
    return list(ventas)


def clientes_frecuentes(minimo=2):
    """Clientes con al menos `minimo` pedidos PAGADOS (los pendientes y anulados no cuentan), de más a menos
    pedidos y por nombre si empatan. Devuelve [{'nombre', 'pedidos_pagados'}, ...].
    Pista: Count admite un filter=Q(...).
    """
    clientes = (
        Cliente.objects.annotate(
            pedidos_pagados=Count('pedidos', filter=Q(pedidos__estado=Pedido.PAGADO))
        )
        .filter(pedidos_pagados__gte=minimo)
        .order_by('-pedidos_pagados', 'nombre')
        .values('nombre', 'pedidos_pagados')
    )
    return list(clientes)


def detalle_pedido(pedido_id):
    """Detalle de un pedido, o None si no existe.

    Devuelve {'pedido', 'cliente' (nombre), 'estado', 'lineas': [{'producto', 'cantidad', 'precio_unitario',
    'subtotal'}], 'total'} con importes en Decimal.
    Tiene que resolverse en DOS consultas a la base de datos, tenga las líneas que tenga: una para el pedido
    con su cliente y otra para las líneas con su producto (select_related).
    """
    try:
        pedido = Pedido.objects.select_related('cliente').get(pk=pedido_id)
    except Pedido.DoesNotExist:
        return None

    lineas = []
    total = Decimal('0.00')
    for linea in pedido.lineas.select_related('producto'):
        subtotal = linea.cantidad * linea.precio_unitario
        lineas.append({
            'producto': linea.producto.nombre,
            'cantidad': linea.cantidad,
            'precio_unitario': linea.precio_unitario,
            'subtotal': subtotal,
        })
        total += subtotal

    return {
        'pedido': pedido.pk,
        'cliente': pedido.cliente.nombre,
        'estado': pedido.estado,
        'lineas': lineas,
        'total': total,
    }
