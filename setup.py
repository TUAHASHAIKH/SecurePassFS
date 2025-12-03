from setuptools import setup, find_packages

setup(
    name="securepassfs",
    version="0.1.0",
    description="An Encrypted Filesystem-based Password Wallet",
    author="SecurePassFS Team",
    packages=find_packages(),
    install_requires=[
        "cryptography>=41.0.0",
        "argon2-cffi>=23.1.0",
        "pynacl>=1.5.0",
        "click>=8.1.0",
        "pyperclip>=1.8.2",
        "rich>=13.0.0",
    ],
    entry_points={
        "console_scripts": [
            "securepassfs=securepassfs.cli.main:cli",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Education",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
