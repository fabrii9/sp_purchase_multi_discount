# Purchase Multi Discount

Módulo para Odoo 18 que agrega dos descuentos porcentuales adicionales en líneas de órdenes de compra y facturas de proveedor.

## Funcionalidad

- En cada línea de compra y factura de proveedor se pueden registrar tres descuentos porcentuales:
  - **Disc.%** – campo estándar de Odoo.
  - **Disc.2 (%)** – descuento adicional.
  - **Disc.3 (%)** – descuento adicional.
- Los tres descuentos se aplican de forma **secuencial**, nunca sumados.
- El subtotal, impuestos y total se calculan sobre el precio unitario neto resultante.
- El precio unitario visible sigue siendo el precio bruto; los descuentos actúan solo en el cálculo.

## Fórmula

```
price_net = price_unit
price_net *= (1 - discount / 100)
price_net *= (1 - discount2 / 100)
price_net *= (1 - discount3 / 100)
```

## Ejemplo

| Campo | Valor |
|-------|-------|
| Precio unitario | 100.00 |
| Disc.% | 10.00 |
| Disc.2 (%) | 5.00 |
| Disc.3 (%) | 2.00 |

Cálculo:

```
100 * (1 - 10/100) = 90.00
90 * (1 - 5/100) = 85.50
85.5 * (1 - 2/100) = 83.79
```

Para una cantidad de 2 unidades y un impuesto del 21 % (tax excluded):

- Subtotal sin impuestos: `2 * 83.79 = 167.58`
- Impuestos: `167.58 * 0.21 = 35.19`
- Total: `167.58 + 35.19 = 202.77`

## Instalación

1. Copiar la carpeta `sp_purchase_multi_discount` dentro de un directorio incluido en `addons_path`.
2. Actualizar la lista de aplicaciones.
3. Buscar **Purchase Multi Discount** e instalar.

No requiere configuración adicional.

## Flujo Purchase Order → Vendor Bill

1. Se crea una RFQ / Purchase Order con los tres descuentos en cada línea.
2. Al confirmar la orden, los totales se recalculan automáticamente.
3. Al crear la factura de proveedor desde la orden, los tres descuentos se transfieren a las líneas de `account.move.line`.
4. En la factura de proveedor los descuentos siguen siendo editables y recalculan subtotal, impuestos y total.

## Reportes modificados

- **Purchase Order / RFQ** (`purchase.report_purchaseorder_document`): se agregan las columnas **Disc.2 (%)** y **Disc.3 (%)** junto a la columna de descuento estándar.
- **Vendor Bill / Vendor Credit Note** (`account.report_invoice_document`): se agregan las mismas columnas, mostrándose únicamente en facturas de proveedor (`in_invoice`, `in_refund`).

## Campos agregados

| Modelo | Campo | Etiqueta | Tipo |
|--------|-------|----------|------|
| `purchase.order.line` | `discount2` | Disc.2 (%) | Float |
| `purchase.order.line` | `discount3` | Disc.3 (%) | Float |
| `account.move.line` | `discount2` | Disc.2 (%) | Float |
| `account.move.line` | `discount3` | Disc.3 (%) | Float |

## Auditoría / Chatter

Cada vez que se modifica alguno de los tres descuentos en una línea de compra o de factura, se registra un mensaje en el chatter del documento padre indicando:

- producto / descripción de la línea,
- campo modificado,
- valor anterior,
- valor nuevo.

No se generan mensajes si el valor no cambió realmente.

## Dependencias

- `purchase`
- `account`
- `mail`

## Compatibilidad

- Odoo 18 Community y Enterprise.
- Python estándar de Odoo, sin librerías externas.
- Compatible con instalaciones On Premise y Odoo.sh.

## Limitaciones conocidas

- Los descuentos adicionales son siempre porcentuales.
- No se agregan descuentos globales a nivel de orden o factura.
- No modifica el precio unitario almacenado; solo afecta los cálculos de totales y valoración de stock.
