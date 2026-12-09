from setuptools import find_packages, setup

package_name = 'light_tracker_serial'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools', 'pyserial'],
    zip_safe=True,
    maintainer='Oscar Martinez',
    maintainer_email='oscarmtz.delao@gmail.com',
    description='Paquete ROS 2 Humble (M3) para comunicación serial entre ESP32 y ROS 2.',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'serial_bridge = light_tracker_serial.serial_bridge_node:main',
        ],
    },
)
