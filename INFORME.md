# Recompra a 90 días | Online Retail II

**Resultado principal:** 2.462 de 5.249 clientes identificados volvieron a comprar en otra factura durante los 90 días posteriores a su primera compra observada: **46,90 %**. El cálculo pondera clientes, no medias mensuales. Abarca 21 cohortes con seguimiento completo, de diciembre de 2009 a agosto de 2011.

| Cohorte | Clientes | Recompraron | Porcentaje |
|---|---:|---:|---:|
| Diciembre de 2009 | 955 | 586 | 61,36 % |
| Diciembre de 2010 | 76 | 12 | 15,79 % |
| Agosto de 2011 | 106 | 54 | 50,94 % |

La diferencia entre los dos diciembres no demuestra un deterioro comercial. No hay historial anterior a diciembre de 2009 y parte de la primera cohorte podría llevar tiempo comprando. Al excluir ese primer mes, el resultado agrupado es **43,69 %** (1.876 de 4.294).

**Cobertura.** Se leyeron 525.461 y 541.910 filas de las dos hojas oficiales de UCI, 1.067.371 en total. Faltaba el identificador de cliente en 243.007 líneas (22,77 %); no se imputaron. Solo cuentan líneas con cantidad y precio positivos, factura no vacía y sin prefijo de cancelación C. Se consolidaron las líneas por cliente y factura, incluidas 776 combinaciones presentes en ambas hojas. Se tomó el primer instante válido por factura. El intervalo excluye la primera compra e incluye exactamente el día 90 a la misma hora.

**Cierre.** El último dato es del 9 de diciembre de 2011 a las 12:50. Solo 32 de 189 clientes de septiembre tenían seguimiento suficiente; 22 recompraron. Al incluir esos 32, el valor global pasa al **47,04 %** (2.484 de 5.281). No se asignó un fracaso a los 597 clientes sin seguimiento completo. No se estimó una tasa para octubre–diciembre de 2011.

**¿Son 90 días sin recompra un abandono?** En las mismas 18 cohortes con seguimiento completo a 180 días (4.933 personas), las tasas acumuladas fueron 22,72 % a 30 días, 37,62 % a 60, 46,54 % a 90 y 62,38 % a 180. De los 2.637 compradores sin recompra a 90 días, 781 (29,62 %) regresaron en los 90 días siguientes. No sabemos si recibieron promociones. Antes de atribuir ventas a recordatorios, proponemos un experimento con asignación aleatoria y un grupo de control, detallado en `DECISION.md`.

**Tiempo hasta la primera recompra.** Si al día 90 el cliente aún no había regresado, la probabilidad estimada de que volviera durante los 30 días siguientes fue del 12,98 % (Kaplan–Meier). Al inicio de ese intervalo quedaban 2.797 compradores bajo observación: 361 recompraron y para 40 terminó el seguimiento sin recompra registrada. En las 18 cohortes con seguimiento completo a 180 días, la proporción observada equivalente fue del 12,74 % (336/2.637). Los grupos no son idénticos. La estacionalidad puede afectar a la estimación. No se puede deducir la fecha óptima para una campaña sin un experimento.

**Verificación.** Pruebas automáticas de regresión, más 16 combinaciones de filtros, seis intervalos, dos exportaciones y comprobación de ancho móvil. SQL y Python coincidieron en los recuentos mensuales; dos ejecuciones produjeron CSV idénticos. Los datos no permiten inferir causalidad ni beneficios económicos. Véanse `retention.csv`, `eligible.csv`, `coverage.csv`, `profile.json` y `source.json` para la trazabilidad.
