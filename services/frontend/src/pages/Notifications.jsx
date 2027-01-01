
import { useEffect, useState } from "react";
import api from "../services/api";

function Notifications() {
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchNotifications = async () => {
      try {
        const response = await api.get("/notifications/notifications");

        const data = response.data;
        setNotifications(
          Array.isArray(data) ? data : data.notifications || []
        );
      } catch (err) {
        setError(
          err.response?.data?.message ||
          "Unable to load notifications."
        );
      } finally {
        setLoading(false);
      }
    };

    fetchNotifications();
  }, []);

  return (
    <div className="notifications-container">
      <h1>My Notifications</h1>

      {loading && <p>Loading notifications...</p>}

      {error && <p className="error">{error}</p>}

      {!loading && !error && notifications.length === 0 && (
        <p>No notifications available.</p>
      )}

      {notifications.map((notification) => (
        <div
          className="notification-card"
          key={notification.id || notification.notification_id}
        >
          <h3>{notification.event_type || notification.type}</h3>

          <p>
            {notification.message ||
              notification.status ||
              "Notification update"}
          </p>

          <span>
            Status: {notification.status || "UNKNOWN"}
          </span>
        </div>
      ))}
    </div>
  );
}

export default Notifications;
