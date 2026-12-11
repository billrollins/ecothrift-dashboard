release: python manage.py release_check && python manage.py migrate && python manage.py createcachetable
web: MALLOC_ARENA_MAX=2 PYTHONMALLOC=malloc gunicorn ecothrift.wsgi --log-file - --timeout 120 --worker-class gthread --workers 2 --threads 8 --keep-alive 95
