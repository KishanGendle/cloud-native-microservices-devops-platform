
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";

function Checkout() {
  const navigate = useNavigate();

  const [cart, setCart] = useState([]);
  const [paymentMethod, setPaymentMethod] = useState("UPI");
  const [loading, setLoading] = useState(false);
  const [cartLoading, setCartLoading] = useState(true);
  const [error, setError] = useState("");

  // Fetch cart items
  useEffect(() => {
    const fetchCart = async () => {
      try {
        const response = await api.get("/cart/cart");
        const data = response.data;

        const items = Array.isArray(data)
          ? data
          : data.cart?.items || data.items || [];

        setCart(items);
      } catch (err) {
        setError(
          err.response?.data?.message ||
          err.response?.data?.error ||
          "Unable to load cart."
        );
      } finally {
        setCartLoading(false);
      }
    };

    fetchCart();
  }, []);

  // Calculate total amount
  const total = cart.reduce(
    (sum, item) =>
      sum +
      Number(item.price || 0) * Number(item.quantity || 0),
    0
  );

  // Place order and process payment
  const placeOrder = async () => {
    if (loading) return;

    if (cart.length === 0) {
      setError("Your cart is empty.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      // Step 1: Create order
      const orderResponse = await api.post("/orders/orders", {
        items: cart.map((item) => ({
          product_id: Number(item.product_id),
          name: item.name || item.product_name,
          quantity: Number(item.quantity),
          price: Number(item.price),
        })),
      });

      const order =
        orderResponse.data.order || orderResponse.data;

      const orderId = order.order_id || order.id;

      if (!orderId) {
        throw new Error(
          "Order created, but order ID was not returned."
        );
      }

      // Step 2: Process simulated payment
      const paymentResponse = await api.post(
        "/payments/payments",
        {
          order_id: orderId,
          amount: total,
          method: paymentMethod,
        }
      );

      const payment = paymentResponse.data.payment;

      // Step 3: Verify payment status
      if (!payment || payment.status !== "SUCCESS") {
        throw new Error(
          payment?.failure_reason || "Payment failed."
        );
      }

      // Step 4: Clear cart only after successful payment
      await api.delete("/cart/cart");

      // Step 5: Show confirmation
      alert(
        `Order placed successfully!\nOrder ID: ${orderId}\nPayment ID: ${payment.payment_id}`
      );

      navigate("/orders");
    } catch (err) {
      setError(
        err.response?.data?.message ||
        err.response?.data?.error ||
        err.message ||
        "Checkout failed. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  if (cartLoading) {
    return <p className="page-title">Loading checkout...</p>;
  }

  return (
    <div className="checkout-container">
      <h1>Checkout</h1>

      {error && <p className="error">{error}</p>}

      <div className="checkout-card">
        <h2>Order Summary</h2>

        {cart.length === 0 ? (
          <p>Your cart is empty. Please add products first.</p>
        ) : (
          <>
            {cart.map((item) => (
              <div
                className="checkout-item"
                key={item.product_id}
              >
                <span>
                  {item.name || item.product_name}
                </span>

                <span>
                  {item.quantity} × ₹{item.price}
                </span>
              </div>
            ))}

            <h2>Total: ₹{total.toFixed(2)}</h2>

            <h3>Payment Method</h3>

            <select
              value={paymentMethod}
              onChange={(e) =>
                setPaymentMethod(e.target.value)
              }
              disabled={loading}
            >
              <option value="UPI">UPI</option>
              <option value="CARD">Card</option>
              <option value="NETBANKING">Net Banking</option>
              <option value="WALLET">Wallet</option>
            </select>

            <button
              onClick={placeOrder}
              disabled={loading || cart.length === 0}
            >
              {loading ? "Processing..." : "Place Order"}
            </button>
          </>
        )}
      </div>
    </div>
  );
}

export default Checkout;