FROM python:3.13
COPY . /app
WORKDIR /app
RUN pip install .
RUN python -m unittest discover -s tests
RUN mritopng --help