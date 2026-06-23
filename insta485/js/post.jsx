import React, { useEffect, useState } from "react";
import dayjs from "dayjs";
import relativeTime from "dayjs/plugin/relativeTime";
import utc from "dayjs/plugin/utc";

dayjs.extend(relativeTime);
dayjs.extend(utc);

export default function Post({ url }) {
  // useState
  const [post, setPost] = useState(null);
  const [now, setNow] = useState(dayjs());
  const [commentInput, setCommentInput] = useState("");

  // update "now" every minute
  useEffect(() => {
    const timer = setInterval(() => {
      setNow(dayjs());
    }, 60000);
    return () => clearInterval(timer);
  }, []);

  // fetch post detail JSON
  useEffect(() => {
    let ignoreStaleRequest = false;

    fetch(url, { credentials: "same-origin" })
      .then((response) => {
        if (!response.ok) throw Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((data) => {
        if (!ignoreStaleRequest) {
          setPost(data);
        }
      })
      .catch((error) => {
        console.log("Post fetch error:", url, error);
      });

    return () => {
      ignoreStaleRequest = true;
    };
  }, [url]);

  function likeUpdate() {
    if (!post || !post.likes) return;

    if (post.likes.lognameLikesThis) {
      // Unlike
      fetch(post.likes.url, {
        method: "DELETE",
        credentials: "same-origin",
      })
        .then((response) => {
          if (!response.ok) throw Error();
          setPost((prev) => ({
            ...prev,
            likes: {
              ...prev.likes,
              lognameLikesThis: false,
              numLikes: prev.likes.numLikes - 1,
              url: null,
            },
          }));
        })
        .catch((error) => {
          console.log("Unlike failed:", error);
        });
    } else {
      // Like
      fetch(`/api/v1/likes/?postid=${post.postid}`, {
        method: "POST",
        credentials: "same-origin",
      })
        .then((response) => {
          if (!response.ok) throw Error();
          return response.json();
        })
        .then((data) => {
          setPost((prev) => ({
            ...prev,
            likes: {
              ...prev.likes,
              lognameLikesThis: true,
              numLikes: prev.likes.numLikes + 1,
              url: data.url,
            },
          }));
        })
        .catch((error) => {
          console.log("Like failed:", error);
        });
    }
  }

  function cmtCreate(event) {
    event.preventDefault();

    if (!commentInput.trim()) return;

    fetch(`/api/v1/comments/?postid=${post.postid}`, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: commentInput }),
    })
      .then((response) => {
        if (!response.ok) throw Error();
        return response.json();
      })
      .then((data) => {
        setPost((prev) => ({
          ...prev,
          comments: [...prev.comments, data],
        }));
        setCommentInput("");
      })
      .catch((error) => {
        console.log("Comment create failed:", error);
      });
  }

  function cmtDelete(cmtUrl, cmtId) {
    fetch(cmtUrl, {
      method: "DELETE",
      credentials: "same-origin",
    })
      .then((response) => {
        if (!response.ok) throw Error();
        setPost((prev) => {
          if (!prev) return prev;
          return {
            ...prev,
            comments: prev.comments.filter((c) => c.commentid !== cmtId),
          };
        });
      })
      .catch((error) => {
        console.log("Delete failed:", error);
      });
  }

  if (post === null || !post.likes) {
    return <div>Loading post…</div>;
  }

  const createdLocal = dayjs.utc(post.created).local();
  const timeAgo = createdLocal.from(now);
  const doubleClick = () => {
    if (!post.likes.lognameLikesThis) {
      likeUpdate();
    }
  };

  return (
    <div className="post">
      <div className="post-header">
        <a href={post.ownerShowUrl}>
          <img src={post.ownerImgUrl} alt={`${post.owner} profile`} />
        </a>
        <a href={post.ownerShowUrl}>
          <strong>{post.owner}</strong>
        </a>
        {/* Timestamp */}
        <a href={post.postShowUrl} data-testid="post-time-ago">
          {timeAgo}
        </a>
      </div>

      {/* Image */}
      <img src={post.imgUrl} alt="post_image" onDoubleClick={doubleClick} />

      <div className="post-likes">
        <button
          type="button"
          data-testid="like-unlike-button"
          onClick={likeUpdate}
        >
          {post.likes.lognameLikesThis ? "♥ Liked" : "♡ Like"}
        </button>
        <p>
          {post.likes.numLikes === 1
            ? "1 like"
            : `${post.likes.numLikes} likes`}
        </p>
      </div>

      <div className="comments">
        {post.comments.map((comment) => (
          <div key={comment.commentid}>
            <a href={comment.ownerShowUrl}>{comment.owner}</a>{" "}
            <span data-testid="comment-text">{comment.text}</span>
            {comment.lognameOwnsThis && (
              <button
                data-testid="delete-comment-button"
                onClick={() => cmtDelete(comment.url, comment.commentid)}
                >Remove</button>
            )}
          </div>
        ))}
      </div>

      <form data-testid="comment-form" onSubmit={cmtCreate}>
        <input
          type="text"
          aria-label="Add a comment"
          placeholder="Add a comment…"
          value={commentInput}
          onChange={(e) => setCommentInput(e.target.value)}
        />
      </form>
    </div>
  );
}
