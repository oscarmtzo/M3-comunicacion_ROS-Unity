#!/usr/bin/env python3
import json
import time
import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_srvs.srv import SetBool, Trigger
import serial


class SerialBridgeNode(Node):
    def __init__(self):
        super().__init__('esp32_serial_bridge')

        # Parámetros configurables
        self.declare_parameter('serial_port', '/dev/ttyUSB0')
        self.declare_parameter('baud_rate', 115200)
        self.declare_parameter('read_period', 0.05)  # 20 Hz

        self.serial_port = self.get_parameter('serial_port').get_parameter_value().string_value
        self.baud_rate = self.get_parameter('baud_rate').get_parameter_value().integer_value
        read_period = self.get_parameter('read_period').get_parameter_value().double_value

        self.ser = None
        self.start_time = time.time()
        self.last_rx_time = None
        self.sequence_count = 0

        # Publicadores
        self.telemetry_pub = self.create_publisher(String, '/light_tracker/telemetry', 10)
        self.heartbeat_pub = self.create_publisher(String, '/light_tracker/heartbeat', 10)

        # Suscriptor (comandos hacia ESP32)
        self.control_sub = self.create_subscription(
            String,
            '/light_tracker/control_cmd',
            self.control_callback,
            10
        )

        # Servicios
        self.mode_srv = self.create_service(
            SetBool,
            '/light_tracker/set_auto_mode',
            self.set_auto_mode_callback
        )
        self.conn_srv = self.create_service(
            Trigger,
            '/light_tracker/check_connection',
            self.check_connection_callback
        )

        # Timers
        self.read_timer = self.create_timer(read_period, self.read_serial_data)
        self.heartbeat_timer = self.create_timer(1.0, self.publish_heartbeat)

        self.connect_serial()
        self.get_logger().info(
            f'Nodo serial M3 iniciado (puerto={self.serial_port}, baud={self.baud_rate}).'
        )

    def connect_serial(self):
        if self.ser is not None and self.ser.is_open:
            return True
        try:
            self.ser = serial.Serial(self.serial_port, self.baud_rate, timeout=0.05)
            self.get_logger().info(f'Conectado a ESP32 en {self.serial_port}.')
            return True
        except serial.SerialException as e:
            self.ser = None
            self.get_logger().warn(f'No se pudo abrir {self.serial_port}: {e}')
            return False

    def read_serial_data(self):
        if self.ser is None or not self.ser.is_open:
            return

        try:
            while self.ser.in_waiting > 0:
                raw_line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                if not raw_line:
                    continue
                self.process_and_publish(raw_line)
        except serial.SerialException as e:
            self.get_logger().error(f'Error de lectura serial: {e}')
            self.close_serial()

    def process_and_publish(self, raw_line: str):
        try:
            data = json.loads(raw_line)
        except json.JSONDecodeError:
            self.get_logger().warn(f'Trama serial no válida (no JSON): {raw_line}')
            return

        # Procesar y normalizar datos físicos recibidos de la ESP32
        processed = {
            'timestamp': time.time(),
            'ldr_top_left': int(data.get('ldr_top_left', 0)),
            'ldr_top_right': int(data.get('ldr_top_right', 0)),
            'ldr_bottom_left': int(data.get('ldr_bottom_left', 0)),
            'ldr_bottom_right': int(data.get('ldr_bottom_right', 0)),
            'current_pan_angle': float(data.get('current_pan_angle', 0.0)),
            'current_tilt_angle': float(data.get('current_tilt_angle', 0.0)),
            'mode': str(data.get('mode', 'AUTO')),
        }

        msg = String()
        msg.data = json.dumps(processed)
        self.telemetry_pub.publish(msg)
        self.last_rx_time = time.time()

    def control_callback(self, msg: String):
        try:
            payload = json.loads(msg.data)
        except json.JSONDecodeError as e:
            self.get_logger().error(f'Comando JSON inválido en /light_tracker/control_cmd: {e}')
            return

        self.send_to_esp32(payload)

    def send_to_esp32(self, payload: dict) -> bool:
        if self.ser is None or not self.ser.is_open:
            if not self.connect_serial():
                self.get_logger().warn('ESP32 desconectada; comando no enviado.')
                return False
        try:
            line = json.dumps(payload) + '\n'
            self.ser.write(line.encode('utf-8'))
            return True
        except serial.SerialException as e:
            self.get_logger().error(f'Error al escribir en serial: {e}')
            self.close_serial()
            return False

    def set_auto_mode_callback(self, request: SetBool.Request, response: SetBool.Response):
        cmd = {'enable_auto_mode': bool(request.data)}
        ok = self.send_to_esp32(cmd)
        response.success = ok
        if ok:
            mode_str = 'AUTO' if request.data else 'MANUAL'
            response.message = f'Comando enviado a ESP32: modo {mode_str}.'
        else:
            response.message = 'Error: ESP32 no conectada por serial.'
        return response

    def check_connection_callback(self, request: Trigger.Request, response: Trigger.Response):
        is_open = self.ser is not None and self.ser.is_open
        if not is_open:
            is_open = self.connect_serial()

        response.success = is_open
        if is_open:
            last_rx = (
                f'{round(time.time() - self.last_rx_time, 2)}s'
                if self.last_rx_time is not None
                else 'sin datos aún'
            )
            response.message = f'Serial conectado en {self.serial_port} (último dato: {last_rx}).'
        else:
            response.message = f'Serial desconectado en {self.serial_port}.'
        return response

    def publish_heartbeat(self):
        self.sequence_count += 1
        connected = self.ser is not None and self.ser.is_open
        status = 'OK' if connected else 'DISCONNECTED'

        heartbeat = {
            'status': status,
            'sequence': self.sequence_count,
            'uptime_seconds': round(time.time() - self.start_time, 2),
        }
        msg = String()
        msg.data = json.dumps(heartbeat)
        self.heartbeat_pub.publish(msg)

    def close_serial(self):
        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None


def main(args=None):
    rclpy.init(args=args)
    node = SerialBridgeNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.close_serial()
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
