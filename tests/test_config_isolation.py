def test_app_uses_testing_config(app):
    assert app.config["TESTING"] is True
    assert app.config["DEBUG"] is False


def test_tests_never_point_at_the_dev_or_prod_database(app):
    database = app.config["DATABASE"]
    assert database.endswith("test.db")
    assert "dev.db" not in database
    assert "recipes.db" not in database


def test_orm_and_raw_sql_use_the_same_database(app):
    database = app.config["DATABASE"]
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    assert uri == "sqlite:///" + database
    assert "dev.db" not in uri
    assert "recipes.db" not in uri