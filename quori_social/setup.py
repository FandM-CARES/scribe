from setuptools import find_packages, setup
from glob import glob

package_name = 'quori_social'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*_launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Willie Wilson',
    maintainer_email='jrw@fandm.edu',
    description='Social robot interface bridge for Quori robot',
    license='MIT',
    entry_points={
        'console_scripts': [
            'quori_social_node = quori_social.quori_social_node:main',
        ],
    },
)
