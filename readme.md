


```sh
python3.11 -m venv .venv
source .venv/bin/activate

pip install django==4.2

pip freeze > requirements.txt

touch .env
touch .gitignore

django-admin startproject config .

mkdir apps
cd apps
django-admin startapp core
django-admin startapp common
django-admin startapp media
django-admin startapp authentication

# install python-dotenv to manage environment variables
pip install python-dotenv
pip install -r requirements.txt

# migrate database
python manage.py makemigrations
python manage.py migrate

# create superuser
python manage.py createsuperuser

# run server
python manage.py runserver


django-admin startapp datalake
django-admin startapp dwh
django-admin startapp 
```