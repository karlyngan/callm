"""callm 安装配置"""
from setuptools import setup, find_packages
from pathlib import Path

# 读取README
this_directory = Path(__file__).parent
long_description = ""
readme_file = this_directory / "README.md"
if readme_file.exists():
    long_description = readme_file.read_text(encoding='utf-8')

setup(
    name="callm",
    version="0.2.0",
    author="TuJian Team",
    author_email="your-email@example.com",
    description="Unified LLM calling manager with prompt management",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/callm",
    packages=find_packages(),
    include_package_data=True,
    package_data={
        'callm': ['../configs/**/*.yaml'],
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "openai>=1.0.0",
        "pyyaml>=6.0",
        "tenacity>=8.0.0",
        "jinja2>=3.0.0",
    ],
    extras_require={
        'dev': [
            'pytest>=7.0.0',
            'pytest-asyncio>=0.21.0',
            'black>=23.0.0',
            'flake8>=6.0.0',
        ],
        'rich': [
            'rich>=13.0.0',
        ],
        'cli': [
            'click>=8.0.0',
            'rich>=13.0.0',
        ],
    },
    entry_points={
        'console_scripts': [
            'callm=callm.cli:main',
        ],
    },
)
