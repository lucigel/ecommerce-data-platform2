"use client";

import { ShoppingCart } from "lucide-react";
import Link from "next/link";

import { ProductImage } from "@/components/product/product-image";
import { Rating } from "@/components/ui/misc";
import { useCartMutations } from "@/hooks/use-cart-mutations";
import type { Product } from "@/lib/types";
import { formatPrice } from "@/lib/utils";

export function ProductCard({
  product,
  onView,
}: {
  product: Product;
  onView?: (productId: string) => void;
}) {
  const { addToCart, add } = useCartMutations();
  const outOfStock = product.stock <= 0;
  const lowStock = !outOfStock && product.stock <= 10;

  return (
    <div className="group relative flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm transition duration-200 hover:-translate-y-1 hover:shadow-lg">
      <Link
        href={`/products/${product.id}`}
        onClick={() => onView?.(product.id)}
        className="relative block aspect-square overflow-hidden"
      >
        <div className="h-full w-full transition duration-300 group-hover:scale-105">
          <ProductImage product={product} />
        </div>
        {outOfStock && (
          <span className="absolute left-2.5 top-2.5 rounded-full bg-slate-900/80 px-2.5 py-1 text-xs font-medium text-white backdrop-blur">
            Out of stock
          </span>
        )}
        {lowStock && (
          <span className="absolute left-2.5 top-2.5 rounded-full bg-amber-500/90 px-2.5 py-1 text-xs font-medium text-white backdrop-blur">
            Only {product.stock} left
          </span>
        )}
      </Link>

      <div className="flex flex-1 flex-col p-4">
        {product.category && (
          <span className="text-[11px] font-medium uppercase tracking-wide text-brand-600">
            {product.category.name}
          </span>
        )}
        <Link
          href={`/products/${product.id}`}
          onClick={() => onView?.(product.id)}
          className="mt-0.5 line-clamp-2 text-sm font-semibold text-slate-800 hover:text-brand-600"
        >
          {product.name}
        </Link>
        <div className="mt-1.5">
          <Rating value={product.avg_rating} />
        </div>
        <div className="mt-auto flex items-center justify-between pt-3">
          <span className="text-lg font-bold text-slate-900">{formatPrice(product.price)}</span>
          <button
            onClick={() => addToCart(product.id)}
            disabled={outOfStock || add.isPending}
            className="rounded-xl bg-brand-600 p-2.5 text-white shadow-sm transition hover:bg-brand-700 hover:shadow disabled:bg-slate-200 disabled:text-slate-400"
            aria-label="Add to cart"
          >
            <ShoppingCart className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

export function ProductGridSkeleton({ count = 8 }: { count?: number }) {
  return (
    <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
          <div className="skeleton aspect-square" />
          <div className="space-y-2 p-4">
            <div className="skeleton h-3 w-1/3 rounded" />
            <div className="skeleton h-4 w-3/4 rounded" />
            <div className="skeleton h-5 w-1/2 rounded" />
          </div>
        </div>
      ))}
    </div>
  );
}
