from setuptools import find_packages, setup

package_name = 'quori_head_server'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(),
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch',
         ['launch/head_action_server.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Willie Wilson',
    maintainer_email='jrw@fandm.edu',
    description='Action server for Quori head movement',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'head_action_server = quori_head_server.head_action_server:main',
        ],
    },
)
