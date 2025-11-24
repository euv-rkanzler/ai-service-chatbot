# Standalone Crawler

To run the application locally follow the instructions below.

## Prerequisites

1. Install Git: `apt-get install git`
2. Install pip for Python: `apt-get install python3-pip`
3. [Install virtualenv:](https://virtualenv.pypa.io/en/latest/) `apt-get install virtualenv`
3. [Install Atlas](https://atlasgo.io/guides/orms/sqlalchemy/getting-started#installation)

## Clone repository

```
git clone https://github.com/euv-rkanzler/ai-service-chatbot.git
git checkout dev/standalone-crawler
```

## Install required Python libraries

Create a isolated virtual python environment.

```
cd ai-service-chatbot/crawler
python3 -m venv venv
```

Activate virtual python environment and install the project requirements.

```
source ./venv/bin/activate
pip install -r requirements.txt
```

## Run the application

Initialize the database.

```
python3 setup_db.py
```

Run the crawler script.

```
python3 crawler.py
```