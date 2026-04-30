# import flask and its components
from flask import *

# import the pymysql model - it helps us to create a connection between python flask and mysql databse
import pymysql

# create a flask applicatoion and give it a name
app = flask(__name__)

# below is the sign up rout
@app.rout("/api/signup", method=[POST])
def signup():
    if request.method == "POST":
        #extract the different details entered on the form
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        phone = request.form["phone"]
        role = request.form["role"]

        # establish a connection betwn python flask and mysql database
        