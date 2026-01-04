import os

from dotenv import load_dotenv

from app.helpers.database_sdk.modals import Database

load_dotenv()

URI = os.getenv('DB_URI')
db_table = 'rc_sim'


def get_connection(table, just_read=True, replicaset='rs0'):
    global db_table
    db_table = table
    return Database(URI).table(table, replicaset=replicaset, just_read=just_read)


def get_collection(db, collection_name, just_read=True) -> Database.table:
    return db[collection_name]


def get_session():
    return Database(URI).session()
