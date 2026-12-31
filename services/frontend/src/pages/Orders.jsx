
import { useEffect, useState } from "react";
import api from "../services/api";

function Orders() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Fetch orders from Order Service
  useEffect(() => {
    const fetchOrders = async () => {
      try {
        const response = await api.get("/orders/orders");
        const data = response.data;

        const orderList = Array.isArray(data)
          ? data
          : data.orders || [];

        setOrders(orderList);
      } catch (err) {
        setError(
          err.response?.data?.message ||
          err.response?.data?.error ||
          "Unable to load orders. Please check Order Service."
        );
      } finally {
        setLoading(false);
      }
    };

    fetchOrders();
  }, []);

  if (loading) {
    return <p className="page-title">Loading your orders...</p>;
  }

  return (
    <div className="orders-container">
      <h1>My Orders</h1>

      {error && <p className="error">{error}</p>}

      {!error && orders.length === 0 && (
        <p>You haven't placed any orders yet.</p>
      )}

      <div className="orders-list">
        {orders.map((order) => {
          const orderId = order.id || order.order_id;
          const items = Array.isArray(order.items)
            ? order.items
            : [];

          const total =
            order.total_amount ??
            order.total ??
            items.reduce(
              (sum, item) =>
                sum +
                Number(item.price || 0) *
                  Number(item.quantity || 0),
              0
            );

          return (
            <div className="order-card" key={orderId}>
              <div className="order-header">
                <h3>Order #{orderId}</h3>

                <span className="order-status">
                  {order.status || "PENDING"}
                </span>
              </div>

              <p>
                Total: ₹{Number(total).toFixed(2)}
              </p>

              <p>
                Date:{" "}
                {order.created_at
                  ? new Date(order.created_at).toLocaleString()
                  : "Not available"}
              </p>

              {items.length > 0 && (
                <div>
                  <h4>Items</h4>

                  {items.map((item, index) => (
                    <p key={item.product_id || index}>
                      {item.name ||
                        item.product_name ||
                        item.product_id}
                      {" — "}
                      Quantity: {item.quantity}
                    </p>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default Orders;
