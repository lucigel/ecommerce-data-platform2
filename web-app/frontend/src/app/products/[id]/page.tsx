"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Minus, Plus, ShoppingCart } from "lucide-react";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { ProductCard } from "@/components/product/product-card";
import { ProductImage } from "@/components/product/product-image";
import { Button } from "@/components/ui/button";
import { Rating, Spinner, StatusBadge } from "@/components/ui/misc";
import { useCartMutations } from "@/hooks/use-cart-mutations";
import { api, ApiError } from "@/lib/api";
import { trackEvent } from "@/lib/session";
import { formatDate, formatPrice } from "@/lib/utils";
import { useAuth } from "@/store/auth";

export default function ProductDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [qty, setQty] = useState(1);
  const { addToCart, add } = useCartMutations();

  const { data: product, isLoading } = useQuery({
    queryKey: ["product", id],
    queryFn: () => api.getProduct(id),
  });

  const { data: reviews } = useQuery({
    queryKey: ["reviews", id],
    queryFn: () => api.listReviews(id),
  });

  const { data: related } = useQuery({
    queryKey: ["related", id],
    queryFn: () => api.getRelatedProducts(id),
  });

  useEffect(() => {
    if (product) {
      trackEvent("product_view", {
        product_id: product.id,
        product_name: product.name,
        category: product.category?.name,
        price: Number(product.price),
      });
    }
  }, [product]);

  if (isLoading) {
    return (
      <div className="flex justify-center py-20">
        <Spinner className="h-8 w-8" />
      </div>
    );
  }
  if (!product) return <p className="py-20 text-center text-slate-500">Product not found.</p>;

  const outOfStock = product.stock <= 0;

  return (
    <div className="space-y-10">
      <div className="grid gap-8 md:grid-cols-2">
        <div className="relative aspect-square overflow-hidden rounded-2xl border border-slate-200 bg-slate-100">
          <ProductImage product={product} priority />
        </div>

        <div>
          {product.category && (
            <span className="text-sm text-slate-500">{product.category.name}</span>
          )}
          <h1 className="mt-1 text-2xl font-bold text-slate-900">{product.name}</h1>
          <div className="mt-2">
            <Rating value={product.avg_rating} />
          </div>
          <p className="mt-4 text-3xl font-bold text-slate-900">{formatPrice(product.price)}</p>

          <div className="mt-3">
            {outOfStock ? (
              <StatusBadge status="cancelled" />
            ) : (
              <span className="text-sm text-green-600">In stock — {product.stock} available</span>
            )}
          </div>

          <p className="mt-4 whitespace-pre-line text-sm leading-relaxed text-slate-600">
            {product.description}
          </p>

          {!outOfStock && (
            <div className="mt-6 flex items-center gap-4">
              <div className="flex items-center rounded-lg border border-slate-300">
                <button
                  onClick={() => setQty((q) => Math.max(1, q - 1))}
                  className="px-3 py-2 text-slate-600 hover:bg-slate-50"
                >
                  <Minus className="h-4 w-4" />
                </button>
                <span className="w-10 text-center text-sm font-medium">{qty}</span>
                <button
                  onClick={() => setQty((q) => Math.min(product.stock, q + 1))}
                  className="px-3 py-2 text-slate-600 hover:bg-slate-50"
                >
                  <Plus className="h-4 w-4" />
                </button>
              </div>
              <Button size="lg" onClick={() => addToCart(product.id, qty)} disabled={add.isPending}>
                <ShoppingCart className="h-5 w-5" /> Add to cart
              </Button>
            </div>
          )}
        </div>
      </div>

      {/* Reviews */}
      <section>
        <h2 className="mb-4 text-xl font-bold text-slate-900">
          Reviews {reviews && reviews.length > 0 && `(${reviews.length})`}
        </h2>
        <ReviewForm productId={product.id} />
        <div className="mt-6 space-y-4">
          {reviews && reviews.length > 0 ? (
            reviews.map((r) => (
              <div key={r.id} className="rounded-xl border border-slate-200 bg-white p-4">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-slate-800">{r.user_name ?? "Anonymous"}</span>
                  <span className="text-xs text-slate-400">{formatDate(r.created_at)}</span>
                </div>
                <div className="mt-1 text-amber-500">{"★".repeat(r.rating)}<span className="text-slate-300">{"★".repeat(5 - r.rating)}</span></div>
                {r.comment && <p className="mt-2 text-sm text-slate-600">{r.comment}</p>}
              </div>
            ))
          ) : (
            <p className="text-sm text-slate-500">No reviews yet. Be the first!</p>
          )}
        </div>
      </section>

      {/* Related products */}
      {related && related.length > 0 && (
        <section>
          <h2 className="mb-4 text-xl font-bold text-slate-900">Sản phẩm liên quan</h2>
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
            {related.slice(0, 4).map((p) => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

function ReviewForm({ productId }: { productId: string }) {
  const user = useAuth((s) => s.user);
  const qc = useQueryClient();
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState("");

  const mutation = useMutation({
    mutationFn: () => api.createReview(productId, { rating, comment: comment || undefined }),
    onSuccess: () => {
      trackEvent("review_submitted", { product_id: productId, rating, has_comment: !!comment });
      qc.invalidateQueries({ queryKey: ["reviews", productId] });
      qc.invalidateQueries({ queryKey: ["product", productId] });
      setComment("");
      toast.success("Review submitted!");
    },
    onError: (e: ApiError) => toast.error(e.message),
  });

  if (!user) {
    return (
      <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-500">
        Sign in to write a review.
      </p>
    );
  }

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        mutation.mutate();
      }}
      className="rounded-xl border border-slate-200 bg-white p-4"
    >
      <div className="flex items-center gap-2">
        <span className="text-sm font-medium text-slate-700">Your rating:</span>
        {[1, 2, 3, 4, 5].map((n) => (
          <button
            key={n}
            type="button"
            onClick={() => setRating(n)}
            className={n <= rating ? "text-amber-500" : "text-slate-300"}
          >
            ★
          </button>
        ))}
      </div>
      <textarea
        value={comment}
        onChange={(e) => setComment(e.target.value)}
        placeholder="Share your thoughts (optional)"
        rows={3}
        className="mt-3 w-full rounded-lg border border-slate-300 p-2 text-sm outline-none focus:border-brand-500"
      />
      <Button type="submit" size="sm" className="mt-3" disabled={mutation.isPending}>
        {mutation.isPending ? "Submitting..." : "Submit review"}
      </Button>
    </form>
  );
}
