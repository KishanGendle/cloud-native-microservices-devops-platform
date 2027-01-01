
import { useEffect, useState } from "react";
import api from "../services/api";
import ProductCard from "../components/ProductCard";

function Home() {
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const fetchProducts = async () => {
      try {
        const response = await api.get("/products/products");

        const data = response.data;
        setProducts(Array.isArray(data) ? data : data.products || []);
      } catch (err) {
        setError(
          err.response?.data?.message ||
          "Unable to load products. Please check the API Gateway."
        );
      } finally {
        setLoading(false);
      }
    };

    fetchProducts();
  }, []);

  const addToCart = async (product) => {
    try {
        await api.post("/cart/cart/items", {
        product_id: product.id,
        name: product.name,
        price: product.price,
        quantity: 1,
        });

        alert("Product added to cart!");
    } catch (err) {
        alert(
        err.response?.data?.message ||
        "Unable to add product to cart."
        );
    }
    };

  return (
    <div className="home-container">
      <section className="hero">
        <h1>Welcome to CloudMart</h1>
        <p>Your one-stop cloud-powered shopping platform.</p>
      </section>

      <h2>Our Products</h2>

      {loading && <p>Loading products...</p>}
      {error && <p className="error">{error}</p>}

      {!loading && !error && products.length === 0 && (
        <p>No products available.</p>
      )}

      <div className="product-grid">
        {products.map((product) => (
          <ProductCard
            key={product.id}
            product={product}
            onAddToCart={addToCart}
          />
        ))}
      </div>
    </div>
  );
}

export default Home;
