# Django4Shell checker

Check whether your deployment uses a Django release affected by Django4Shell ([CVE-2026-124827](https://www.djangoproject.com/weblog/2026/dec/02/security-releases/)). The checker runs locally and reads Python package metadata and, optionally, application source. It requires Python 3.10 or later and uses only the standard library.

## Run the check

Use the same Python interpreter as the application to read the installed Django version.

```sh
python3 check.py
```

If you have the exact version from a deployment or lockfile, pass it explicitly. Add `--project` to locate `RasterField` references in your own Python source.

```sh
python3 check.py --django-version 6.0.10 --project /path/to/your/django-project
```

Review any references for user-controlled input in a PostGIS-backed application, including admin forms, model forms, and writable serializers. The source review is a starting point and can miss dynamic code, dependencies, and generated files. Its findings do not change the exit code.

| Exit | Meaning |
| --- | --- |
| `0` | The installed or supplied version includes the fix in this release series. |
| `1` | The version is below the first fixed release in an affected series. |
| `2` | The check could not classify the version, or an argument was invalid. |

The first fixed upstream releases are **5.2.20**, **6.0.11**, and **6.1.4**. The check covers these three stable series. For older unsupported releases, plan an upgrade to a supported release. For distro packages or custom builds, verify any backported fixes with the package maintainer. [Django security release](https://www.djangoproject.com/weblog/2026/dec/02/security-releases/)

## Run the tests

```sh
python3 -m unittest -v
```
