"""REST API for comments."""
import flask
import insta485

from insta485.api.posts import check_cookie_and_auth
from insta485.api.likes import abort_check, check_posts_exist


def _get_text_from_request():
    """Support both JSON body and form body."""
    data = flask.request.get_json(silent=True)
    if isinstance(data, dict) and "text" in data:
        return data.get("text", "")
    # httpie default key=value often becomes form-encoded
    return flask.request.form.get("text", "")


@insta485.app.route("/api/v1/comments/", methods=["POST"])
def create_comment():
    """Create a comment for a post. Return 201 on success."""
    logname = check_cookie_and_auth()

    postid = flask.request.args.get("postid", type=int)
    if postid is None:
        flask.abort(400)

    text = _get_text_from_request()
    if text is None:
        flask.abort(400)
    text = text.strip()
    if text == "":
        flask.abort(400)

    connection = insta485.model.get_db()

    check_posts_exist(postid)

    connection.execute(
        "INSERT INTO comments(owner, postid, text) VALUES(?, ?, ?)",
        (logname, postid, text),
    )
    connection.commit()

    commentid = connection.execute(
        "SELECT last_insert_rowid() AS commentid"
    ).fetchone()["commentid"]

    resp = {
        "commentid": commentid,
        "lognameOwnsThis": True,
        "owner": logname,
        "ownerShowUrl": f"/users/{logname}/",
        "text": text,
        "url": f"/api/v1/comments/{commentid}/",
    }
    return flask.jsonify(**resp), 201


@insta485.app.route("/api/v1/comments/<int:commentid>/", methods=["DELETE"])
def delete_comment(commentid):
    """Delete a comment. Return 204 on success."""
    logname = check_cookie_and_auth()
    connection = insta485.model.get_db()

    row = connection.execute(
        "SELECT commentid, owner FROM comments WHERE commentid = ?",
        (commentid,),
    ).fetchone()

    abort_check(row, logname)

    connection.execute("DELETE FROM comments WHERE commentid = ?",
                       (commentid,))
    connection.commit()
    return ("", 204)
