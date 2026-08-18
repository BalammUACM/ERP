# 🚀 Módulo Central de Inventario y Logística (Back-End ERP)

Este repositorio contiene el núcleo funcional de un sistema de gestión empresarial (ERP) enfocado en el control de inventarios, stock multifactorial y trazabilidad logística. El proyecto ha sido desarrollado en Python aplicando un enfoque estricto en la arquitectura limpia, consistencia relacional y el aseguramiento de la calidad del software (QA) mediante pruebas automatizadas.

---

## 📊 Arquitectura de la Base de Datos (Modelo ER)

El diseño del sistema se basó firmemente en un modelado Entidad-Relación previo. Este mapa arquitectónico garantiza la integridad referencial de los datos y la inmutabilidad de la auditoría histórica de movimientos:

![Diagrama Entidad-Relación](./diagrama.png)

### Fortalezas del Diseño Relacional Implementado:

- **Relación Muchos a Muchos (Producto-Proveedor):** Permite mapear qué proveedores surten qué productos específicos y a qué costos de adquisición particulares.
- **Trazabilidad de Movimientos:** Estructura inmutable para el registro histórico de entradas, salidas y mermas (evitando modificaciones directas sin rastro).

---

## 🛠️ Tecnologías y Ecosistema Utilizados

- **Python 3.12** como lenguaje core del backend.
- **FastAPI** para la exposición de endpoints REST API de alto rendimiento.
- **SQLAlchemy** como Mapeo Objeto-Relacional (ORM) para la capa de persistencia y protección nativa contra inyecciones SQL.
- **Pydantic** para la validación estricta de esquemas de datos entrantes (Data Transfer Objects / DTOs).
- **SQLite** como motor relacional transaccional para entornos aislados de pruebas.
- **PyTest** para la suite automatizada de verificación de reglas de negocio.

---

## 📐 Enfoque en Calidad y Reglas de Negocio (QA)

El sistema actúa como un escudo de calidad antes de que los datos alteren el estado del negocio, validando escenarios críticos:

1. **Prevención de Stock Negativo:** Bloqueo transaccional inmediato si se intenta realizar una salida/despacho superior a las existencias físicas actuales en un almacén determinado.
2. **Unicidad de Catálogo:** Restricciones de unicidad a nivel base de datos para impedir duplicación de códigos identificadores de productos.
3. **Validación Numérica de Capas (DTO):** Los datos entrantes por la API son sanitizados e inspeccionados para asegurar que los precios y existencias no registren valores negativos.

---

## 🧪 Cobertura de Pruebas Automatizadas

Se cuenta con una suite de pruebas de integración que valida de forma automatizada tanto los flujos de éxito como el comportamiento defensivo ante errores de negocio provocados intencionalmente.

Para ejecutar los tests de manera local de forma detallada:

```bash
pytest test_main.py -v
```

### Reporte de Ejecución Exitoso en Consola:

```text
test_main.py::test_registrar_producto_exitoso PASSED
test_main.py::test_registrar_producto_duplicado_falla PASSED
test_main.py::test_movimiento_entrada_inventario_exitoso PASSED
test_main.py::test_movimiento_salida_insuficiente_falla PASSED

======= 4 passed, 6 warnings in 1.41s =======
```
