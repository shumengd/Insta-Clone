"""Views for accounts in Insta485."""
import flask
import insta485


@insta485.app.route("/accounts/login/")
def show_login():
    """Render the login page if the user is not logged in."""
    logname = flask.session.get("logname")

    if logname is not None:
        return flask.redirect("/")

    return flask.render_template("login.html")


@insta485.app.route("/accounts/create/")
def show_create():
    """Render the create account page if the user is not logged in."""
    logname = flask.session.get("logname")

    if logname is not None:
        return flask.redirect("/accounts/edit/")

    return flask.render_template("create.html")


@insta485.app.route("/accounts/delete/")
def show_delete():
    """Render the delete account page if the user is not logged in."""
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")

    if logname is None:
        # display delete account confirmation page
        return flask.redirect("/accounts/login/")

    return flask.render_template(
        "delete.html",
        logname=flask.session['logname']
    )


@insta485.app.route("/accounts/edit/")
def show_edit():
    """Render the edit account page if the user is not logged in."""
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")
    if logname is None:
        return flask.redirect("/accounts/login/")

    connection = insta485.model.get_db()
    edit = connection.execute(
        """
        SELECT username, fullname, email, filename
        FROM users
        WHERE username = ?
        """,
        (logname,)
    )
    user = edit.fetchone()

    return flask.render_template(
        'edit.html',
        user=user
    )


@insta485.app.route("/accounts/password/")
def show_password():
    """Render the change password page if the user is not logged in."""
    if "logname" not in flask.session:
        return flask.redirect(flask.url_for("show_login"))
    logname = flask.session.get("logname")
    if logname is None:
        flask.abort(403)

    return flask.render_template("password.html")


@insta485.app.route("/accounts/auth/", methods=["GET"])
def auth():
    """Check authentication status for logged user."""
    logname = flask.session.get("logname")
    if logname is None:
        flask.abort(403)
    return "", 200
