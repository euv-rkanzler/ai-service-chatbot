from db import Document, UrlConfig
from atlas_provider_sqlalchemy.ddl import print_ddl

print_ddl("sqlite", [Document, UrlConfig])