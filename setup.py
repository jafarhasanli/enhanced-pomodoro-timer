from pathlib import Path
from setuptools import setup, find_packages

requirements_path = Path("requirements.txt")
requirements = requirements_path.read_text(encoding="utf-8").splitlines() if requirements_path.exists() else []

setup(
    name="enhanced-pomodoro-timer",
    version="1.0.1",
    description="An enhanced Pomodoro timer with productivity tracking and analytics",
    packages=find_packages(),
    install_requires=requirements,
    python_requires=">=3.8",
    entry_points={
        "console_scripts": [
            "pomodoro-timer=src.enhanced_pomodoro:main",
        ],
    },
    include_package_data=True,
    package_data={
        "src": [],
    },
    author="Jafar Hasanli",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)
