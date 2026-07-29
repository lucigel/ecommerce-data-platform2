"use client";

import { useQuery } from "@tanstack/react-query";
import { Minus, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { ProductImage } from "@/components/product/product-image";
import { Button } from "@/components/ui/button";
import { EmptyState, Spinner } from "@/components/ui/misc";
import { useCartMutations } from "@/hooks/use-cart-mutations";
import { api } from "@/lib/api";
import { formatPrice } from "@/lib/utils";
import { useAuth } from "@/store/auth";

export default function CartPage() {
  const router = useRouter();
  const { user, isHydrated } = useAuth();
  const { update, remove } = useCartMutations();

  const { data: cart, isLoading } = useQuery({
    queryKey: ["cart"],
    queryFn: api.getCart,
    enabled: !!user,
  });

  useEffect(() => {
    if (isHydrated && !user) router.replace("/login");
  }, [isHydrated, user, router]);

  if (!isHydrated || (user && isLoading)) {
    return (
      <div className="flex justify-center py-20">
        <Spinner className="h-8 w-8" />
      </div>
    );
  }
  if (!user) return null;

  if (!cart || cart.items.length === 0) {
    return (
      <EmptyState
        title="Your cart is empty"
        description="Add some products to get started."
        action={{ label: "Browse products", href: "/products" }}
      />
    );
  }

  return (
    <div>
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Shopping cart</h1>
      <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
        <div className="space-y-3">
          {cart.items.map((item) => (
            <div
              key={item.product_id}
              className="flex items-center gap-4 rounded-xl border border-slate-200 bg-white p-4"
            >
              <Link
                href={`/products/${item.product_id}`}
                className="h-16 w-16 shrink-0 overflow-hidden rounded-lg border border-slate-200"
              >
                <ProductImage product={{ name: item.product_name, category: null }} />
              </Link>
              <Link
                href={`/products/${item.product_id}`}
                className="flex-1 font-medium text-slate-800 hover:text-brand-600"
              >
                {item.product_name}
                <span className="mt-0.5 block text-sm text-slate-500">
                  {formatPrice(item.unit_price)} each
                </span>
              </Link>

              <div className="flex items-center rounded-lg border border-slate-300">
                <button
                  onClick={() =>
                    update.mutate({
                      productId: item.product_id,
                      quantity: Math.max(1, item.quantity - 1),
                    })
                  }
                  className="px-2 py-1.5 text-slate-600 hover:bg-slate-50"
                >
                  <Minus className="h-3.5 w-3.5" />
                </button>
                <span className="w-8 text-center text-sm">{item.quantity}</span>
                <button
                  onClick={() =>
                    update.mutate({ productId: item.product_id, quantity: item.quantity + 1 })
                  }
                  className="px-2 py-1.5 text-slate-600 hover:bg-slate-50"
                >
                  <Plus className="h-3.5 w-3.5" />
                </button>
              </div>

              <span className="w-20 text-right font-semibold text-slate-900">
                {formatPrice(item.subtotal)}
              </span>

              <button
                onClick={() => remove.mutate(item.product_id)}
                className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600"
                aria-label="Remove"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>

        <div className="h-fit rounded-xl border border-slate-200 bg-white p-5">
          <h2 className="text-lg font-semibold text-slate-900">Order summary</h2>
          <div className="mt-4 flex justify-between text-sm text-slate-600">
            <span>Items ({cart.item_count})</span>
            <span>{formatPrice(cart.total)}</span>
          </div>
          <div className="mt-2 flex justify-between text-sm text-slate-600">
            <span>Shipping</span>
            <span className="text-green-600">Free</span>
          </div>
          <div className="mt-4 flex justify-between border-t border-slate-200 pt-4 text-base font-bold text-slate-900">
            <span>Total</span>
            <span>{formatPrice(cart.total)}</span>
          </div>
          <Button size="lg" className="mt-5 w-full" onClick={() => router.push("/checkout")}>
            Proceed to checkout
          </Button>
        </div>
      </div>
    </div>
  );
}
