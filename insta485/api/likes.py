"""REST API for likes."""
import flask
import insta485

from insta485.api.posts import check_cookie_and_auth


@insta485.app.route("/api/v1/likes/", methods=["POST"])
def create_like():
    """Return 201 if created, 200 if already exists."""
    logname = check_cookie_and_auth()
    connection = insta485.model.get_db()

    postid = flask.request.args.get("postid", type=int)
    if postid is None:
        flask.abort(400)

    check_posts_exist(postid)

    # If like already exists -> 200 with existing like object
    existing = connection.execute(
        """
        SELECT likeid
        FROM likes
        WHERE postid = ? AND owner = ?
        """,
        (postid, logname),
    ).fetchone()

    if existing is not None:
        likeid = existing["likeid"]
        return flask.jsonify(likeid=likeid,
                             url=f"/api/v1/likes/{likeid}/"), 200

    # Create new like -> 201
    connection.execute(
        "INSERT INTO likes(owner, postid) VALUES(?, ?)",
        (logname, postid),
    )
    connection.commit()
    likeid = connection.execute(
        "SELECT last_insert_rowid() AS likeid").fetchone()["likeid"]
    return flask.jsonify(likeid=likeid,
                         url=f"/api/v1/likes/{likeid}/"), 201


@insta485.app.route("/api/v1/likes/<int:likeid>/", methods=["DELETE"])
def delete_like(likeid):
    """Delete a like. Return 204 on success."""
    logname = check_cookie_and_auth()
    connection = insta485.model.get_db()

    row = connection.execute(
        "SELECT likeid, owner FROM likes WHERE likeid = ?",
        (likeid,),
    ).fetchone()

    abort_check(row, logname)

    connection.execute("DELETE FROM likes WHERE likeid = ?",
                       (likeid,))
    connection.commit()
    return ("", 204)


def abort_check(row, logname):
    """Abort sentence."""
    if row is None:
        flask.abort(404)

    if row["owner"] != logname:
        flask.abort(403)


def check_posts_exist(postid):
    """Abort 404 if postid not exists."""
    connection = insta485.model.get_db()

    # 404 if postid out of range
    post_exists = connection.execute(
        "SELECT 1 FROM posts WHERE postid = ?",
        (postid,),
    ).fetchone()
    if post_exists is None:
        flask.abort(404)
