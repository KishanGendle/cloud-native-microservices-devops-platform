
import { useEffect, useState } from "react";
import api from "../services/api";

function Cart() {
  const [cart, setCart] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Fetch cart items from Cart Service
  const fetchCart = async () => {
    try {
      setError("");

      const response = await api.get("/cart/cart");
      const data = response.data;

      // Backend response: { cart: { items: [...] } }
      const items = Array.isArray(data)
        ? data
        : data.cart?.items || data.items || [];

      setCart(items);
    } catch (err) {
      setError(
        err.response?.data?.message ||
        "Unable to load cart. Please check Cart Service."
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCart();
  }, []);

  // Update product quantity
  const updateQuantity = async (item, quantity) => {
    if (quantity < 1) return;

    try {
      await api.put(
        `/cart/cart/items/${item.product_id}`,
        { quantity }
      );

      await fetchCart();
    } catch (err) {
      alert(
        err.response?.data?.message ||
        "Unable to update quantity."
      );
    }
  };

  // Remove product from cart
  const removeItem = async (item) => {
    try {
      await api.delete(
        `/cart/cart/items/${item.product_id}`
      );

      await fetchCart();
    } catch (err) {
      alert(
        err.response?.data?.message ||
        "Unable to remove item."
      );
    }
  };

  // Calculate total price
  const total = cart.reduce(
    (sum, item) =>
      sum + Number(item.price || 0) * Number(item.quantity || 0),
    0
  );

  if (loading) {
    return <p className="page-title">Loading cart...</p>;
  }

  return (
    <div className="cart-container">
      <h1>My Shopping Cart</h1>

      {error && <p className="error">{error}</p>}

      {!error && cart.length === 0 && (
        <p>Your cart is empty.</p>
      )}

      {cart.map((item) => (
        <div className="cart-item" key={item.product_id}>
          <div>
            <h3>
              {item.name || item.product_name || item.product_id}
            </h3>

            <p>Price: ₹{item.price}</p>

            <p>
              Subtotal: ₹
              {(Number(item.price) * Number(item.quantity)).toFixed(2)}
            </p>
          </div>

          <div className="quantity-controls">
            <button
              onClick={() =>
                updateQuantity(item, item.quantity - 1)
              }
              disabled={item.quantity <= 1}
            >
              -
            </button>

            <span>{item.quantity}</span>

            <button
              onClick={() =>
                updateQuantity(item, item.quantity + 1)
              }
            >
              +
            </button>
          </div>

          <button
            className="remove-button"
            onClick={() => removeItem(item)}
          >
            Remove
          </button>
        </div>
      ))}

      {cart.length > 0 && (
        <div className="cart-total">
          <h2>Total: ₹{total.toFixed(2)}</h2>

          <button
            onClick={() => {
              window.location.href = "/checkout";
            }}
          >
            Proceed to Checkout
          </button>
        </div>
      )}
    </div>
  );
}

export default Cart;