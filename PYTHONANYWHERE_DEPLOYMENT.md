# PythonAnywhere Deployment

## 1. Upload your project

- Upload the full `Online_Learning_Platform` folder to PythonAnywhere, or push it to GitHub and clone it there.
- Keep the `Vaish` Django project directory intact.

## 2. Create a virtualenv

In PythonAnywhere Bash:

```bash
mkvirtualenv --python=python3.12 vaishenv
pip install -r /home/yourusername/Online_Learning_Platform/requirements.txt
```

Replace `/home/yourusername/Online_Learning_Platform` with the actual path on PythonAnywhere.

## 3. Update Django settings

In `Vaish/Vaish/settings.py`:

```python
DEBUG = False
ALLOWED_HOSTS = ['yourusername.pythonanywhere.com']
```

Also verify:

```python
STATIC_URL = 'static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
LOGIN_URL = '/login/'
```

## 4. Configure the WSGI file

In the PythonAnywhere Web tab, edit the WSGI configuration file and use this content:

```python
import os
import sys

path = '/home/yourusername/Online_Learning_Platform/Vaish'
if path not in sys.path:
    sys.path.insert(0, path)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Vaish.settings')

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

## 5. Run migrations and collect static

In Bash:

```bash
cd /home/yourusername/Online_Learning_Platform/Vaish
workon vaishenv
python manage.py migrate
python manage.py collectstatic
```

## 6. Configure static and media paths in PythonAnywhere

In the Web tab, add two static mappings:

- URL: `/static/` → Directory: `/home/yourusername/Online_Learning_Platform/Vaish/static`
- URL: `/media/` → Directory: `/home/yourusername/Online_Learning_Platform/Vaish/media`

## 7. Reload your web app

- Click **Reload** in the PythonAnywhere Web dashboard.

## 8. Visit the site

Open:

```
https://yourusername.pythonanywhere.com
```

## Notes

- Use SQLite on PythonAnywhere; it works fine for this app.
- If you plan to upload images and videos, make sure `MEDIA_ROOT` is writable and the `/media/` mapping is set correctly.
