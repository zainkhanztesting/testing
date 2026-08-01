from pydantic import BaseModel, Field
from app.tools.registry import registry
from app.store.database import DatabaseStore

class EmptyArgs(BaseModel):
    pass

class DescribeTableArgs(BaseModel):
    table_name: str = Field(description="Name of table to inspect")

class RunQueryArgs(BaseModel):
    query: str = Field(description="Valid SQL Server T-SQL SELECT query")

@registry.register("list_tables", EmptyArgs)
async def list_tables(db: DatabaseStore):
    """Lists all user tables in the database."""
    sql = "SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE';"
    return await db.execute_read_query(sql)

@registry.register("describe_table", DescribeTableArgs)
async def describe_table(db: DatabaseStore, table_name: str):
    """Inspects columns and data types for a table."""
    sql = f"SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = '{table_name}';"
    return await db.execute_read_query(sql)

@registry.register("run_sql_query", RunQueryArgs)
async def run_sql_query(db: DatabaseStore, query: str):
    """Executes a T-SQL query to inspect data or compute KPIs."""
    return await db.execute_read_query(query)