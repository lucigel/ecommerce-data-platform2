"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { toast } from "sonner";

import { api, ApiError } from "@/lib/api";
import { trackEvent } from "@/lib/session";
import { useAuth } from "@/store/auth";

export function useCartMutations() {
  const qc = useQueryClient();
  const router = useRouter();
  const user = useAuth((s) => s.user);

  const invalidate = () => qc.invalidateQueries({ queryKey: ["cart"] });

  const add = useMutation({
    mutationFn: ({ productId, quantity }: { productId: string; quantity: number }) =>
      api.addToCart(productId, quantity),
    onSuccess: (_data, vars) => {
      invalidate();
      trackEvent("add_to_cart", { product_id: vars.productId, quantity: vars.quantity });
      toast.success("Added to cart");
    },
    onError: (e: ApiError) => toast.error(e.message),
  });

  const update = useMutation({
    mutationFn: ({ productId, quantity }: { productId: string; quantity: number }) =>
      api.updateCartItem(productId, quantity),
    onSuccess: invalidate,
    onError: (e: ApiError) => toast.error(e.message),
  });

  const remove = useMutation({
    mutationFn: (productId: string) => api.removeFromCart(productId),
    onSuccess: (_d, productId) => {
      invalidate();
      trackEvent("remove_from_cart", { product_id: productId });
    },
    onError: (e: ApiError) => toast.error(e.message),
  });

  // Guards adding to cart when not logged in (cart is user-scoped in the backend).
  const addToCart = (productId: string, quantity = 1) => {
    if (!user) {
      toast.info("Please sign in to add items to your cart");
      router.push("/login");
      return;
    }
    add.mutate({ productId, quantity });
  };

  return { add, update, remove, addToCart };
}
