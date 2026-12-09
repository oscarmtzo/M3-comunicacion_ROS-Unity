# light_tracker_serial (M3: Comunicación ESP32 – ROS 2)

Paquete ROS 2 Humble (`ament_python`) para recibir datos físicos de la ESP32 por USB/Serial, procesarlos y exponer publicadores, suscriptores y servicios.

## 1. Compilar y configurar el workspace
```bash
cd ros2_ws
colcon build --packages-select light_tracker_serial
source install/setup.bash
```

## 2. Ejecutar el nodo serial
```bash
ros2 run light_tracker_serial serial_bridge --ros-args -p serial_port:=/dev/ttyUSB0 -p baud_rate:=115200
```

## 3. Verificación con herramientas ROS 2
```bash
# Listar nodos, tópicos y servicios activos
ros2 node list
ros2 topic list
ros2 service list

# Escuchar datos físicos publicados desde la ESP32 (R03)
ros2 topic echo /light_tracker/telemetry
ros2 topic echo /light_tracker/heartbeat

# Enviar comando manual hacia la ESP32
ros2 topic pub --once /light_tracker/control_cmd std_msgs/msg/String '{data: "{\"target_pan_angle\": 90.0, \"target_tilt_angle\": 45.0, \"enable_auto_mode\": false}"}'

# Probar servicios
ros2 service call /light_tracker/check_connection std_srvs/srv/Trigger
ros2 service call /light_tracker/set_auto_mode std_srvs/srv/SetBool "{data: true}"
```
