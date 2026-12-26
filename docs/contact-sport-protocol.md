# Protocolo de bioimpedancia localizada en deportes de contacto

Guía de adquisición y análisis longitudinal para estudiar el estado tisular localizado y su recuperación en deportes de contacto con alta carga mecánica (por ejemplo rugby y otros deportes con sprints, frenadas excéntricas, carga isométrica y colisiones).

> **Instrumento de investigación, no dispositivo médico.** Myohm no está certificado según IEC 60601-1. Este protocolo describe mediciones observacionales para investigación y seguimiento metodológico; **no diagnostica lesiones ni predice desgarros**.

## 1. Requisitos previos y seguridad

Antes de medir sobre personas, cierra los requisitos documentados en [Seguridad](../README.md#safety), [revisión de hardware](hardware-audit.md) y [lista de validación](validation.md):

- **Aprobación y consentimiento:** ejecuta las mediciones únicamente dentro de un protocolo de investigación aprobado y con consentimiento informado. No subas datos de participantes al repositorio.
- **Amplitud de excitación:** compila el firmware con `CONFIG_MYOHM_EXCITATION_MVPP=500` (1,0 Vpp, hasta 0,35 mA rms en cortocircuito) o configúrala por BLE (`0xC018`) una vez validada en banco; no uses el valor de banco por defecto (800 mVpp) sobre personas.
- **Alimentación aislada:** opera únicamente con batería con protecciones verificadas. Desconecta por completo USB, SWD y cualquier instrumento de banco antes de colocar electrodos sobre una persona.
- **Verificación de placa:** valida previamente la unidad sobre cargas patrón R/C en banco y confirma la calibración de RTIA y la repetibilidad del barrido.

## 2. Selección de sitios y tiras de electrodos

Elige una tira flexible de separación fija entre electrodos de voltaje (`VV75`, `VV100` o `VV150`) acorde al tamaño del vientre muscular y **mantén siempre la misma separación (`electrode_spacing_mm`)** en todas las sesiones longitudinales y comparaciones bilaterales de un mismo sitio:

| Músculo (`muscle`) | Demanda principal en deportes de contacto | Tira orientativa (V+–V−) | Referencia anatómica reproducible |
| --- | --- | --- | --- |
| `biceps_femoris` | Sprints, frenadas excéntricas | `100` mm (`150` mm en muslos largos) | Cara posterolateral del muslo, 50 % entre tuberosidad isquiática y cabeza del peroné |
| `semitendinosus` | Sprints, desaceleración | `100` mm | Cara posteromedial del muslo, 50 % entre tuberosidad isquiática y cóndilo medial |
| `adductors` | Cambios de dirección, placaje/tackle | `75` o `100` mm | Cara medial proximal-media del muslo, alineado con el eje longitudinal |
| `vastus_lateralis` / `quadriceps` | Empuje isométrico, colisiones y sitio frecuente de contusiones | `100` o `150` mm | Cara anterolateral/anterior del muslo, 50 % entre espina ilíaca anterosuperior y borde superior de la rótula |
| `calf` | Aceleración e impulso | `75` mm | Vientre muscular de gastrocnemio, tercio proximal posterior de la pierna |

Reglas de colocación:

1. **Alineación con las fibras:** orienta la tira a lo largo del eje longitudinal del músculo y registra el reparo anatómico exacto (en cm o % de longitud segmentaria) para que la colocación sea reproducible entre días.
2. **Simetría bilateral:** mide ambos lados (`right` y `left`) en la misma sesión usando el mismo operador, la misma tira y la misma distancia desde el reparo óseo.
3. **Sin cambios de geometría:** no compares directamente mediciones tomadas con distinta separación de electrodos (`VV75` vs. `VV100`/`VV150`).

## 3. Condiciones de medida y calidad de contacto

La impedancia de contacto piel-electrodo degrada con rapidez la fase en alta frecuencia y puede invalidar la medición (ver [protocolo BLE](../firmware/nrf5340_zephyr/docs/ble-protocol.md#contact-check-payload)):

- **Preparación de la piel:** limpia la zona con alcohol isopropílico y deja secar por completo. Evita cremas, aceites o linimentos; en zonas con vello denso, recorta para asegurar contacto uniforme.
- **Postura y reposo:** el participante debe permanecer **5–10 minutos en reposo** en decúbito supino (sitios anteriores/mediales) o prono (sitios posteriores), con la musculatura relajada y el mismo ángulo articular entre sesiones.
- **Consistencia ambiental y fisiológica:** procura medir a la misma hora del día, en estado de hidratación habitual y evitando crioterapia, calor local o masaje intenso justo antes de las tomas basales.
- **Chequeo de contacto:** cuando el comando `0x0B` esté validado en la unidad física, ejecútalo antes del barrido y corrige la colocación si algún par supera el umbral de alta impedancia.
- **Configuración del barrido:** usa el protocolo estándar de **5 repeticiones de 4 a 198 kHz (48 puntos logarítmicos)** para permitir tanto el filtro de consistencia y ajuste de Cole ([`myohm_spectra.py`](../tools/analysis/myohm_spectra.py)) como el seguimiento a 50 kHz ([`myohm_tracking.py`](../tools/analysis/myohm_tracking.py)).

## 4. Calendario de mediciones

### A. Pretemporada: línea base personal y error de recolocación ($\text{MDC}_{95}$)

1. **Línea base ($\ge 3$ sesiones):** adquiere al menos **3 mediciones basales** por músculo y lado en días separados ($\ge 48\text{ h}$ sin esfuerzo extenuante previo ni contusiones locales), etiquetadas con `session_type=baseline`. La referencia individual es la **mediana** de estas tomas limpias.
2. **Pares de recolocación ($\text{MDC}_{95}$):** en estado de reposo, retira completamente la tira/electrodos, espera 1–2 minutos, vuelve a colocarla desde cero y registra `attempt=1` y `attempt=2` con el mismo `session_id`. Acumular al menos 10 pares por tipo de sitio/operador (mínimo 2 para el cálculo preliminar) permite estimar el cambio mínimo detectable real ($\text{MDC}_{95}$) con [`myohm_tracking.py`](../tools/analysis/myohm_tracking.py).

### B. En temporada: ventana post-partido (24 / 48 / 72 h)

Registra `hours_since_exercise` y realiza tomas bilaterales en los sitios prioritarios del perfil de juego:

- **+24 h post-partido:** captura la respuesta aguda (edema post-esfuerzo y/o contusiones del partido).
- **+48 h post-partido:** punto clave para evaluar la tendencia de recuperación antes de volver a exponer el músculo a cargas máximas de velocidad o contacto.
- **+72 h post-partido (o previo a la sesión principal):** confirma el retorno hacia la mediana basal individual y la estabilidad de la asimetría bilateral.

## 5. Registro de contexto y confusores en deportes de contacto

En deportes de contacto conviven **sobrecarga excéntrica/velocidad**, **fatiga isométrica/colisión** y **trauma directo (golpes/hematomas)**. Registrar el contexto junto a cada barrido es imprescindible para interpretar las curvas:

- **`site_condition`:** registra `normal`, `soreness` (molestia/DOMS) o `contusion` (golpe directo/hematoma en la zona medida). Un golpe directo genera edema intersticial agudo que reduce abruptamente $R_{50}$ y $R_e$; etiquetarlo evita contaminar la línea base personal y evita confundir un hematoma con sobrecarga excéntrica.
- **Carga externa e interna:** documenta en paralelo minutos jugados, percepción subjetiva del esfuerzo (sRPE), exposición a colisiones/scrums y volumen de sprints si está disponible.

## 6. Procesamiento e interpretación

Prepara un archivo `manifest.csv` que apunte a los CSV de cada medición (manteniendo los códigos de sujeto pseudonimizados fuera del repositorio):

```csv
file,subject_code,muscle,side,electrode_spacing_mm,session_id,session_type,attempt,hours_since_exercise,site_condition,cole_json
b1_r.csv,S01,biceps_femoris,right,100,pre-1,baseline,1,48,normal,
b1_r_rep.csv,S01,biceps_femoris,right,100,pre-1,baseline,2,48,normal,
post48_r.csv,S01,biceps_femoris,right,100,m1-48h,post_match,1,48,soreness,post48_r_cole.json
```

Ejecuta primero el ajuste de Cole si necesitas $R_e$ y $R_i$, y luego el seguimiento longitudinal:

```sh
python3 tools/analysis/myohm_spectra.py post48_r.csv > post48_r_cole.json
python3 tools/analysis/myohm_tracking.py track manifest.csv --out tracking_report.json
```

### Guía orientativa de lectura (observacional)

| Patrón observado respecto a la base individual | Lectura metodológica orientativa |
| --- | --- |
| $|\Delta| \le 1 \times \text{MDC}_{95}$ en $\text{PhA}_{50}$, $X_{c50}$ y $R_{50}$, con asimetría bilateral estable | Variación compatible con ruido de recolocación y variabilidad basal habitual. |
| Caída de $\text{PhA}_{50}$ y $X_{c50}$ $> 1 \times \text{MDC}_{95}$ que persiste a 48–72 h (`site_condition != contusion`), especialmente si aumenta la asimetría derecha/izquierda respecto a la base | Señal de recuperación tisular localizada incompleta en el sitio medido; valorar junto con sRPE, dolor percibido y criterio del cuerpo técnico/sanitario. |
| Caída pronunciada de $R_{50}$ y de $R_e$ (en ajuste Cole aceptado) con `site_condition=contusion` | Compatible con acumulación de fluido extracelular/edema por impacto directo; útil para observar la evolución hacia la base sin usar esa toma como basal. |
| Barrido marcado como `quality_flag=needs_review` o ajuste Cole `accepted=false` | Repetir revisión de contacto y colocación antes de sacar conclusiones; no usar para construir línea base ni $\text{MDC}_{95}$. |

La bioimpedancia localizada aporta información estructural y de distribución hídrica local. No mide fatiga central o neuromuscular global, no sustituye la valoración clínica ni permite predecir lesiones de forma determinista.
