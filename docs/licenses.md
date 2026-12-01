# Licenses and provenance

The project-specific Python source, Markdown examples, instructions and tests were written for this release. The repository vendors no third-party code. The design draws on BukoStudio's use of project notes and handoffs. The release uses fictional example data and includes no source, assets or vault content from earlier studio or side projects. Keep the copyright and license notice when redistributing this project. [MIT license](../LICENSE)

## Runtime

The core CLI uses the Python standard library. The optional MCP server installs the official Python SDK through the `mcp>=1.30,<2` extra and uses Pydantic for input validation. The package installer resolves these distributions separately. The project wheel contains the adapter. [Python license](https://docs.python.org/3/license.html) · [SDK license at v1.30.0](https://github.com/modelcontextprotocol/python-sdk/blob/v1.30.0/LICENSE) · [SDK dependency metadata](https://pypi.org/pypi/mcp/1.30.0/json)

The following inventory records the license declarations from a Windows CPython 3.10 resolution of the extra on December 1, 2026. Different platform markers and future dependency releases can change the result. The listed licenses apply to the upstream distributions. Check the notices in the exact wheels you redistribute, including notices for embedded native components and data.

| Declared license | Resolved distributions |
| --- | --- |
| MIT | mcp 1.30.0, anyio 4.16.0, httpx-sse 0.4.3, jsonschema 4.26.0, pydantic 2.14.4, pydantic-core 2.50.5, pydantic-settings 2.15.0, typing-inspection 0.4.5, annotated-types 0.8.0, attrs 26.1.0, exceptiongroup 1.3.2, h11 0.16.0, jsonschema-specifications 2025.9.1, referencing 0.37.0, rpds-py 0.30.0, PyJWT 2.15.1 |
| MIT-0 | cffi 2.1.1 |
| BSD-3-Clause | httpx 0.29.0, httpcore 1.0.9, sse-starlette 3.5.1, starlette 1.7.0, uvicorn 0.54.0, click 8.5.1, idna 3.20, python-dotenv 1.2.4, pycparser 3.11 |
| Apache-2.0 | python-multipart 0.0.32 |
| Apache-2.0 OR BSD-3-Clause | cryptography 50.0.2 |
| PSF-2.0 | typing-extensions 4.16.0 |
| Python Software Foundation License classifier | pywin32 312 |
| MPL-2.0 | certifi 2026.11.20, which supplies a CA certificate bundle derived from Mozilla's root data |

The upstream license texts distinguish code, native libraries and certificate data. [cryptography licenses](https://github.com/pyca/cryptography/blob/main/LICENSE) · [certifi's bundle notice](https://github.com/certifi/python-certifi/blob/master/LICENSE) · [pywin32 release metadata](https://pypi.org/pypi/pywin32/312/json)

To inspect the resolved distributions for your interpreter, install the extra into a fresh virtual environment and run `python -m pip inspect`. Each entry identifies the installed version and its metadata directory. That directory holds any license files shipped in the wheel.

## Build and CI

The build backend is setuptools (MIT). CI uses the PyPA build frontend (MIT) to create a source distribution and build a wheel from it. The CI actions run only on the runner. Their full Git commit IDs appear in the workflow. [setuptools license](https://github.com/pypa/setuptools/blob/main/LICENSE) · [build license](https://github.com/pypa/build/blob/main/LICENSE) · [CI workflow](../.github/workflows/ci.yml)

| Action | Release | Upstream license |
| --- | --- | --- |
| actions/checkout | v7.0.1 | [MIT](https://github.com/actions/checkout/blob/3d3c42e5aac5ba805825da76410c181273ba90b1/LICENSE) |
| actions/setup-python | v7.1.0 | [MIT](https://github.com/actions/setup-python/blob/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0/LICENSE) |
