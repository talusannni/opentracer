"""CortexTrace SDK - Python Package"""

__version__ = "0.1.0"
__author__ = "CortexTrace Team"
__license__ = "MIT"

# For pip installation later
setup_config = {
    "name": "cortextrace-sdk",
    "version": __version__,
    "description": "Python SDK for CortexTrace - AI workflow tracing and debugging",
    "long_description": open("cortextrace_sdk/README.md").read() if os.path.exists("cortextrace_sdk/README.md") else "",
    "author": __author__,
    "license": __license__,
    "packages": ["cortextrace_sdk"],
    "install_requires": [
        "httpx>=0.24.0",
    ],
    "python_requires": ">=3.8",
    "classifiers": [
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
}
