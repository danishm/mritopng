# -*- coding: utf-8 -*-
"""Setup module for mritopng"""
from setuptools import setup

def readme():
    """Function to extract readme text from the README.md file"""
    with open('README.md', encoding='utf-8') as f:
        return f.read()

setup(
    name='mritopng',
    version='2.3',
    description='Easily convert MRI filed based on the DICOM format to a PNG image',
    long_description=readme(),
    long_description_content_type='text/markdown',
    classifiers=[
        'Development Status :: 4 - Beta',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Topic :: Multimedia :: Graphics :: Graphics Conversion',
        'Environment :: Console',
        'Intended Audience :: Healthcare Industry',
        'Intended Audience :: End Users/Desktop'
    ],
    url='https://github.com/danishm/mritopng',
    author='Danish Mujeeb',
    author_email='danish@dsharpapps.com',
    license='MIT',
    packages=['mritopng'],
    zip_safe=False,
    python_requires='>=3',
    install_requires=[
        'pypng',
        'pydicom>=1.0.0',
        'numpy'
    ],
    entry_points={
        'console_scripts': ['mritopng = mritopng.__main__:main'],
    }
)
