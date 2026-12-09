# Proyecto Gemelo Digital – Seguidor de Luz (M3: ESP32 ↔ ROS 2)

Este repositorio contiene el paquete **ROS 2 Humble** correspondiente al **Módulo M3 (Comunicación ESP32 – ROS 2)** del gemelo digital del seguidor de luz.  
Este archivo está estructurado para que cualquier integrante del equipo (o su asistente GenAI) pueda conocer el contrato exacto de comunicación e implementar los módulos faltantes (**M2, M4, M5, M6**) sin ambigüedades.

---

## Estructura actual (M3)

```text
ROS-Unity/
├── README.md                                        # Guía rápida e interfaz del sistema
├── light_tracker_asyncapi.yaml                      # Contrato AsyncAPI 3.0.0 de referencia
└── ros2_ws/
    └── src/
        └── light_tracker_serial/                    # Paquete ROS 2 (ament_python) - M3
            ├── package.xml
            ├── setup.py
            ├── setup.cfg
            ├── README.md                            # Comandos de compilación y pruebas CLI
            ├── resource/light_tracker_serial
            └── light_tracker_serial/
                ├── __init__.py
                └── serial_bridge_node.py            # Nodo puente USB/Serial ↔ ROS 2
```

---

## Qué ya está implementado en M3 (`esp32_serial_bridge`)

El nodo `serial_bridge` (`light_tracker_serial/serial_bridge_node.py`) hace lo siguiente:
1. **Conexión USB/Serial con ESP32** (`pyserial`), configurable por parámetros ROS 2 (`serial_port:=/dev/ttyUSB0`, `baud_rate:=115200`).
2. **Lectura y procesamiento** de líneas JSON enviadas por la ESP32 a 20 Hz (`read_period:=0.05`).
3. **Publicación en ROS 2 (R03)**:
   - `/light_tracker/telemetry` (`std_msgs/msg/String`, JSON)
   - `/light_tracker/heartbeat` (`std_msgs/msg/String`, JSON cada 1 s)
4. **Suscripción de comandos hacia ESP32**:
   - `/light_tracker/control_cmd` (`std_msgs/msg/String`, JSON reenviado por serial con salto de línea `\n`)
5. **Servicios ROS 2**:
   - `/light_tracker/set_auto_mode` (`std_srvs/srv/SetBool`) — Cambia entre modo `AUTO` (`true`) y `MANUAL` (`false`).
   - `/light_tracker/check_connection` (`std_srvs/srv/Trigger`) — Verifica si el puerto serial está abierto y cuándo llegó el último dato.

---

## Contrato de datos para los demás módulos

### Para M2 (Firmware ESP32 – USB/Serial)
- **Baud rate:** `115200`, fin de línea `\n`.
- **ESP32 → ROS 2 (enviar 1 línea JSON por lectura):**
  ```json
  {"ldr_top_left":2048,"ldr_top_right":2100,"ldr_bottom_left":1980,"ldr_bottom_right":2010,"current_pan_angle":90.0,"current_tilt_angle":45.0,"mode":"AUTO"}
  ```
- **ROS 2 → ESP32 (recibir 1 línea JSON por comando):**
  ```json
  {"target_pan_angle":90.0,"target_tilt_angle":45.0,"enable_auto_mode":false}
  ```
  o para cambio rápido de modo desde servicio:
  ```json
  {"enable_auto_mode":true}
  ```

### Para M4 y M5 (ROS-TCP-Endpoint ↔ Unity)
Todos los tópicos usan `std_msgs/msg/String` con `data` serializado en JSON (ver también `light_tracker_asyncapi.yaml`):

- **Suscribirse en Unity a `/light_tracker/telemetry`:**
  ```json
  {
    "timestamp": 1733724000.12,
    "ldr_top_left": 2048,
    "ldr_top_right": 2100,
    "ldr_bottom_left": 1980,
    "ldr_bottom_right": 2010,
    "current_pan_angle": 90.0,
    "current_tilt_angle": 45.0,
    "mode": "AUTO"
  }
  ```
- **Suscribirse en Unity a `/light_tracker/heartbeat` (detección de conexión):**
  ```json
  {
    "status": "OK",
    "sequence": 12,
    "uptime_seconds": 12.01
  }
  ```
  (`status` puede ser `"OK"` o `"DISCONNECTED"`).
- **Publicar desde Unity en `/light_tracker/control_cmd`:**
  ```json
  {
    "target_pan_angle": 90.0,
    "target_tilt_angle": 45.0,
    "enable_auto_mode": false
  }
  ```

---

## Cómo compilar, ejecutar y probar (M3 / M6)

```bash
cd ros2_ws
colcon build --packages-select light_tracker_serial
source install/setup.bash

# Ejecutar nodo (ajustar serial_port según sistema: /dev/ttyUSB0, /dev/ttyACM0, etc.)
ros2 run light_tracker_serial serial_bridge --ros-args -p serial_port:=/dev/ttyUSB0 -p baud_rate:=115200
```

En otra terminal (con `source install/setup.bash`):
```bash
ros2 topic list
ros2 topic echo /light_tracker/telemetry
ros2 service call /light_tracker/check_connection std_srvs/srv/Trigger
ros2 service call /light_tracker/set_auto_mode std_srvs/srv/SetBool "{data: true}"
```
