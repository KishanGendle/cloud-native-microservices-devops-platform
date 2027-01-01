function ProductCard({ product, onAddToCart }) {
  return (
    <div className="product-card">
      <div className="product-image">🛍️</div>

      <h3>{product.name}</h3>

      <p>{product.description}</p>

      <h4>₹{product.price}</h4>

      <button onClick={() => onAddToCart(product)}>
        Add to Cart
      </button>
    </div>
  );
}

export default ProductCard;