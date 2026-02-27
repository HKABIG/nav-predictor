FROM dockerregistry-v2.vih.infineon.com/ifx-base-python:3.11-ubi8

WORKDIR /app

COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

CMD ["python", "main.py"]