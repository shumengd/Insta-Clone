import React, { useEffect, useState } from "react";
import InfiniteScroll from "react-infinite-scroll-component";
import Post from "./post";

export default function Feed() {
  const [posts, setPosts] = useState([]); // [{postid, url}, ...]
  const [next, setNext] = useState(null);
  const [isMore, setIsMore] = useState(true);
  const [loading, setLoading] = useState(true);

  // loading more posts
  const fetchMorePosts = () => {
    if (!next) {
      setIsMore(false);
      return;
    }
    fetch(next, { credentials: "same-origin" })
      .then((response) => {
        if (!response.ok) throw Error("Failed to fetch posts");
        return response.json();
      })
      .then((data) => {
        // update new data
        setPosts((prevPosts) => [...prevPosts, ...data.results]);
        setNext(data.next);

        if (!data.next) {
          setIsMore(false);
        }
      })
      .catch((error) => {
        console.log("Fetch posts failed:", error);
      });
  };

  useEffect(() => {
    let ignore = false;

    fetch("/api/v1/posts/", { credentials: "same-origin" })
      .then((res) => {
        if (!res.ok) throw Error(res.statusText);
        return res.json();
      })
      .then((data) => {
        if (ignore) return;
        setPosts(data.results);
        setNext(data.next); // "" means no more
        setLoading(false);
        if (!data.next) {
          setIsMore(false);
        }
      })
      .catch((err) => console.log(err));

    return () => {
      ignore = true;
    };
  }, []);

  if (loading) return <div className="feed-status">Loading your feed…</div>;

  return (
    <div id="post-list" className="feed">
      <InfiniteScroll
        dataLength={posts.length}
        next={fetchMorePosts}
        hasMore={isMore}
        loader={<p className="feed-status">Loading more moments…</p>}
      >
        {posts.map((p) => (
          <Post key={p.postid} url={p.url} />
        ))}
      </InfiniteScroll>
    </div>
  );
}
