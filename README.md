# Inversor Simulator - InfluxDB 3.0 Project

Este es un proyecto en Python que simula la lectura de un inversor solar y guarda sus datos en InfluxDB 3.0. Emplea una arquitectura de software en capas para asegurar que el sistema sea fácil de mantener y probar.

---

## 📜 Historia de Construcción: ¿Cómo inicializamos este proyecto de InfluxDB?

Para que este proyecto funcionase exactamente como lo hace ahora, tuvimos que pasar por un proceso estructurado inicial enfocado en la **seguridad de arranque**:

1. **La Instalación Base:** InfluxDB 3 Core fue instalado en Windows (mediante un script ejecutado en terminal local). Al finalizar la instalación, el servidor nació "virgen", levantándose en el puerto `8181`.
2. **Generación de la Llave Maestra (Token):** InfluxDB 3 **NO** incluye tokens ni usuarios por defecto. Por ende, utilizamos directamente el binario principal (`influxdb3.exe`) situado en las carpetas de Windows para ejecutar el comando `create token --admin`. Esta fue la única ventana de oportunidad para generar la llave, ya que InfluxDB 3 impide crear o leer nuevos administradores una vez bloqueada su configuración inicial.
3. **Creación de la Base de Datos Exclusiva:** Teniendo en nuestras manos esa credencial larguísima que generó (que empezaba por `apiv3_...`), se usó para poder inyectar otro comando: `influxdb3.exe create database inverter_db --token <NUESTRO_TOKEN_RECIEN_CREADO>`. Esto permitió construir el espacio (`inverter_db`) en donde caerían nuestros datos de panel solar/inversor.
4. **Respaldo Seguro:** Finalmente, tomamos esa larga llave y creamos el archivo oculto `.env` pegándola allí bajo la variable `INFLUXDB_TOKEN`, asegurándonos que cualquier archivo de Python la tomara de ahí silenciosamente sin necesidad de reprogramar los scripts.

---

## Arquitectura del Proyecto

Hemos implementado una arquitectura basada en capas. Los componentes principales son:

- **Configuración (`.env`, `config.py`)**: Centraliza todas las variables de entorno, de forma que el código no exponga contraseñas ni tokens directamente.
- **Dominio (`domain.py`)**: Modela el objeto puro y las reglas de negocio de un Inversor (potencia, corriente, voltajes, etc.) valiéndose de `pydantic`.
- **Repositorio (`repository.py`)**: Aísla el código relacionado con la base de datos (InfluxDB 3.0). Mapea el objeto `InverterMeasurement` al formato Point de InfluxDB y se encarga de enviarlo.
- **Servicios (`simulator.py`)**: Implementa la lógica de la aplicación simulando nueva información (randomizada) cada segundo exacto.
- **Scripts principales (`main.py`, `query_data.py`)**: Puntos de entrada para el usuario. `main.py` levanta el simulador, mientras que `query_data.py` efectúa consultas a la base de datos de manera aislada.

## Parte 1: Explicación de la conexión a la Base de Datos

Para sistemas modernos, InfluxDB evolucionó en su versión 3 a un núcleo llamado "InfluxDB 3 Core" que permite consultas mediante SQL y un rendimiento masivo optimizado mediante Parquet/Arrow.
Nuestra aplicación Python utiliza el paquete oficial **`influxdb3-python`**.

### Flujo de Escritura de Datos (`repository.py`)
1. Inicializamos al cliente de conexión especificando el Host, Base de Datos (`inverter_db`) y un Token de Administrador.
2. Utilizamos la clase constructora auxiliar `Point("measure")` del paquete. Definimos los _tags_ (etiquetas para metadatos como el estado del equipo) y _fields_ (los datos numéricos).
3. Insertamos el "Point" invocando `self.client.write(record=point)`.

### ✅ Control Inteligente de Tokens
Gracias al archivo `auth_manager.py`, este proyecto es a prueba de errores de autenticación.
Si modificas accidentalmente el `.env` o la base de datos revoca el Token, **Python lo detectará**. El sistema capturará el `Error 401 Unauthorized`, llamará al CLI de `influxdb3.exe` de forma transparente, **autogenerará un token nuevo**, refrescará tu archivo `.env`, construirá la base de datos si falta, y reintentará el envío del dato ¡en la misma fracción de segundo y sin que crashee el programa!

Sin embargo, recordemos que InfluxDB por seguridad prohíbe autogenerar un token si ya existe un administrador sin presentar el token original. Por ello, si necesitas generar o manejar tus tokens enteros desde la consola local (CLI), usa este formato:

**Desde tu terminal en la carpeta de InfluxDB (`influxdb3-core-x.x.x`):**
```bash
# 1. Crear el primer token maestro (Si la BD es 100% virgen y nueva)
influxdb3.exe create token --admin

# 2. Generar un SEGUNDO token de respaldo (Requiere que tengas el token original guardado)
influxdb3.exe create token --admin --name "token_respaldo" --token "AQUI_TU_TOKEN_ORIGINAL"

# 3. Crear una base de datos nueva autorizada
influxdb3.exe create database inverter_db --token "AQUI_TU_TOKEN_ORIGINAL"
```

### Flujo de Lectura JSON (`query_data.py`)
A diferencia de esquemas anteriores basados en InfluxQL, empleamos sintaxis **`SQL estándar`** para mayor compatibilidad universal:
```sql
SELECT * FROM "measure" ORDER BY time DESC LIMIT 5
```
El cliente responde con un formato super eficiente "Arrow Table" que finalmente convertimos a un array de diccionarios JSON tradicional.

---

## Parte 2: InfluxDB vs MongoDB 🧠

Te preguntarás ¿Por qué y cómo funciona InfluxDB a diferencia de una base de datos más convencional como MongoDB?

### ¿Qué es y cómo funciona InfluxDB?
InfluxDB es una base de datos **Time-Series (TSDB)**; fue diseñada explícitamente desde cero para tratar series temporales (cantidades masivas de datos y sensores apilados a lo largo del tiempo). 

A diferencia de las bases de datos relacionales tradicionales, InfluxDB asume que TODOS los datos que entra tendrán una huella de tiempo (timestamp). Internamente archiva los puntos (Points) en motores de almacenamiento comprimidos donde el tiempo figura como "llave primaria universal".

### Comparación rápida con MongoDB

| Característica | InfluxDB | MongoDB |
| :--- | :--- | :--- |
| **Arquitectura Principal** | Optimizado para Series Temporales (Time-Series). | Optimizado para Documentos (Páginas, Textos largos, JSON anidados). |
| **Rendimiento de Escritura** | Ultra-Alto. Puede ingerir millones de puntos por segundo gracias a buffers en memoria antes de pasarlos a disco compacto. | Alto. Pero requiere esquemas extensos de indexación al ingerir volumen rápido. |
| **Estructura** | Un *Point* obliga datos planos: Tags (metadatos indexados) y Fields (números sin indexar). | Un *Documento* soporta un JSON profundamente anidado (arrays de arrays, objetos complejos). |
| **Retención (TLD)** | Tiene limpieza nativa (Data Retention). Puedes decirle "Destruye automáticamente datos más viejos a 30 días", eliminando la necesidad de mantención manual masiva. | Eliminar datos en masa (Garbage Collection) puede ser muy tardado y consumir un alto CPU en picos. |
| **Casos de Uso Ideales** | IoT, Monitoreo de GPUs/Servidores, Stock Markets, Equipos fotovoltaicos. | Catálogos de Usuarios, Sistemas de Compras, Comentarios/Redes sociales. |

En resumen, **MongoDB** guardaría un estado complejo que un usuario está trabajando (e.j Tu perfil de Facebook). **InfluxDB**, por su lado, monitorearía cuántos likes han nacido por cada milisegundo por los pasados 5 años en Facebook consumiendo muchísimo menos espacio en disco.

---

---

## ⚙️ Instalación del Proyecto (En otros Computadores)

Si deseas llevar este proyecto a una computadora distinta de donde lo programaste originalmente (ej. compartirlo con un colega o llevarlo a un servidor local), debes seguir esta lista de pasos universales de instalación:

### 1. Clonar y preparar Python
1. Copia toda esta carpeta en la nueva PC. *(Asegúrate de que la PC tenga instalado Python 3).*
2. Abre la terminal en la carpeta del proyecto y crea un entorno virtual nuevo (los entornos de Windows no son trasladables si copias la carpeta `venv`):
   ```bash
   # Opcional pero altamente recomendado:
   python -m venv venv
   ```
3. Activa el entorno e instala las librerías necesarias con el gestor de paquetes de python (Pip):
   ```bash
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
4. Abre el archivo `.env` y modifica la variable `INFLUX_CLI_PATH` para que apunte hacia donde se encuentre el archivo ejecutable (`influxdb3.exe`) descargado en esa computadora específica (si está agregada a tus variables de entorno PATH, simplemente puedes dejarla como `INFLUX_CLI_PATH=influxdb3.exe`).

### 2. Sincronizar InfluxDB (Escoge una ruta)
Dependiendo de qué vayas a hacer con la base de datos en la nueva computadora, debes configurar el archivo `.env`:

* **Ruta A (Conectar remotamente a la PC original):** 
  Si quieres que la nueva computadora trabaje como un "Sensor más" pero guarde los datos en la base de InfluxDB de tu primera computadora, simplemente edita el archivo `.env` en la nueva máquina y cambia `INFLUXDB_HOST=http://127.0.0.1:8181` por la IP local real de la máquina principal en tu red (Por ejemplo `http://192.168.1.15:8181`).

* **Ruta B (Instalar un motor nuevo para desarrollo local):**
  Si prefieres tener un motor paralelo de InfluxDB totalmente desde 0 en la nueva PC:
  1. Instala en esa computadora InfluxDB v3.
  2. Genera un nuevo token ejecutando en esa PC `influxdb3.exe create token --admin`.
  3. Reemplaza el `INFLUXDB_TOKEN` viejo por el nuevo token recién salido del horno en tu `.env`.
  4. Crea tu base de datos corriendo `influxdb3.exe create database inverter_db --token <TUTOKEN>`.

---

## Parte 3: Ejecución del Proyecto (Día a Día)

Sigue estos pasos para operar tu proyecto diariamente o después de instalarlo.

### 1. Activa tu Entorno Virtual
Para mantener las librerías aisladas de tu sistema.
**Símbolo de sistema (CMD):**
```cmd
.\venv\Scripts\activate.bat
```
**PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

### 2. Inyectar datos en InfluxDB (Correr Simulador)
Usa este comando para encender el simulador en tiempo real.
```bash
python main.py
```
*(Para detenerlo usa las teclas `Ctrl+C`)*

### 3. Consultar datos en JSON (Leer DB)
En otra terminal ejecuta:
```bash
python query_data.py
```
