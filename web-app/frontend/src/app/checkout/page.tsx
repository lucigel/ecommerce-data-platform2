"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/misc";
import { api, ApiError } from "@/lib/api";
import { trackEvent } from "@/lib/session";
import type { Order, PaymentMethod } from "@/lib/types";
import { formatPrice } from "@/lib/utils";
import { useAuth } from "@/store/auth";

const addressSchema = z.object({
  street: z.string().min(1, "Required"),
  city: z.string().min(1, "Required"),
  state: z.string().min(1, "Required"),
  zip: z.string().min(1, "Required"),
  country: z.string().min(1, "Required"),
});
type AddressForm = z.infer<typeof addressSchema>;

const PAYMENT_METHODS: { value: PaymentMethod; label: string }[] = [
  { value: "credit_card", label: "Credit card" },
  { value: "bank_transfer", label: "Bank transfer" },
  { value: "cod", label: "Cash on delivery" },
];

export default function CheckoutPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const { user, isHydrated } = useAuth();
  const [step, setStep] = useState(1);
  const [address, setAddress] = useState<AddressForm | null>(null);
  const [payment, setPayment] = useState<PaymentMethod>("credit_card");
  const [placedOrder, setPlacedOrder] = useState<Order | null>(null);

  const { data: cart, isLoading } = useQuery({
    queryKey: ["cart"],
    queryFn: api.getCart,
    enabled: !!user,
  });

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<AddressForm>({
    resolver: zodResolver(addressSchema),
    defaultValues: (user?.address as AddressForm) ?? { country: "VN" },
  });

  useEffect(() => {
    if (isHydrated && !user) router.replace("/login");
  }, [isHydrated, user, router]);

  useEffect(() => {
    if (cart && cart.items.length > 0) {
      trackEvent("checkout_start", {
        cart_total: Number(cart.total),
        item_count: cart.item_count,
      });
    }
  }, [cart]);

  const createOrder = useMutation({
    mutationFn: () =>
      api.createOrder({
        shipping_address: address as unknown as Record<string, string>,
        payment_method: payment,
      }),
    onSuccess: (order) => {
      trackEvent("order_created", {
        order_id: order.id,
        total_amount: Number(order.total_amount),
        item_count: order.items.length,
        payment_method: payment,
      });
      qc.invalidateQueries({ queryKey: ["cart"] });
      qc.invalidateQueries({ queryKey: ["orders"] });
      setPlacedOrder(order);
      setStep(4);
    },
    onError: (e: ApiError) => toast.error(e.message),
  });

  if (!isHydrated || (user && isLoading)) {
    return (
      <div className="flex justify-center py-20">
        <Spinner className="h-8 w-8" />
      </div>
    );
  }
  if (!user) return null;

  // Confirmation
  if (step === 4 && placedOrder) {
    return (
      <div className="mx-auto max-w-lg py-10 text-center">
        <CheckCircle2 className="mx-auto h-16 w-16 text-green-500" />
        <h1 className="mt-4 text-2xl font-bold text-slate-900">Order confirmed!</h1>
        <p className="mt-2 text-sm text-slate-500">
          Your order has been placed successfully.
        </p>
        <div className="mt-6 rounded-xl border border-slate-200 bg-white p-5 text-left">
          <div className="flex justify-between text-sm">
            <span className="text-slate-500">Order ID</span>
            <span className="font-mono font-medium">{placedOrder.id.slice(0, 8)}</span>
          </div>
          <div className="mt-2 flex justify-between text-sm">
            <span className="text-slate-500">Total</span>
            <span className="font-semibold">{formatPrice(placedOrder.total_amount)}</span>
          </div>
          <div className="mt-2 flex justify-between text-sm">
            <span className="text-slate-500">Status</span>
            <span className="capitalize">{placedOrder.status}</span>
          </div>
        </div>
        <div className="mt-6 flex justify-center gap-3">
          <Link
            href={`/orders/${placedOrder.id}`}
            className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-medium text-white hover:bg-brand-700"
          >
            View order
          </Link>
          <Link
            href="/products"
            className="rounded-lg border border-slate-300 px-5 py-2.5 text-sm font-medium text-slate-700 hover:bg-slate-50"
          >
            Continue shopping
          </Link>
        </div>
      </div>
    );
  }

  if (!cart || cart.items.length === 0) {
    return (
      <div className="py-20 text-center text-slate-500">
        Your cart is empty.{" "}
        <Link href="/products" className="text-brand-600 hover:underline">
          Browse products
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-2xl">
      <h1 className="mb-6 text-2xl font-bold text-slate-900">Checkout</h1>

      {/* Stepper */}
      <div className="mb-8 flex items-center justify-center gap-2 text-sm">
        {["Shipping", "Payment", "Review"].map((label, i) => {
          const n = i + 1;
          return (
            <div key={label} className="flex items-center gap-2">
              <span
                className={`flex h-7 w-7 items-center justify-center rounded-full text-xs font-bold ${
                  step >= n ? "bg-brand-600 text-white" : "bg-slate-200 text-slate-500"
                }`}
              >
                {n}
              </span>
              <span className={step >= n ? "text-slate-900" : "text-slate-400"}>{label}</span>
              {n < 3 && <span className="mx-1 text-slate-300">—</span>}
            </div>
          );
        })}
      </div>

      {/* Step 1: Shipping */}
      {step === 1 && (
        <form
          onSubmit={handleSubmit((data) => {
            setAddress(data);
            setStep(2);
          })}
          className="space-y-4 rounded-xl border border-slate-200 bg-white p-6"
        >
          <h2 className="font-semibold text-slate-900">Shipping address</h2>
          <div>
            <label className="mb-1 block text-sm text-slate-600">Street</label>
            <Input {...register("street")} />
            {errors.street && <p className="mt-1 text-xs text-red-600">{errors.street.message}</p>}
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="mb-1 block text-sm text-slate-600">City</label>
              <Input {...register("city")} />
              {errors.city && <p className="mt-1 text-xs text-red-600">{errors.city.message}</p>}
            </div>
            <div>
              <label className="mb-1 block text-sm text-slate-600">State</label>
              <Input {...register("state")} />
              {errors.state && <p className="mt-1 text-xs text-red-600">{errors.state.message}</p>}
            </div>
            <div>
              <label className="mb-1 block text-sm text-slate-600">ZIP</label>
              <Input {...register("zip")} />
              {errors.zip && <p className="mt-1 text-xs text-red-600">{errors.zip.message}</p>}
            </div>
            <div>
              <label className="mb-1 block text-sm text-slate-600">Country</label>
              <Input {...register("country")} />
              {errors.country && (
                <p className="mt-1 text-xs text-red-600">{errors.country.message}</p>
              )}
            </div>
          </div>
          <Button type="submit" size="lg" className="w-full">
            Continue to payment
          </Button>
        </form>
      )}

      {/* Step 2: Payment */}
      {step === 2 && (
        <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-6">
          <h2 className="font-semibold text-slate-900">Payment method</h2>
          <div className="space-y-2">
            {PAYMENT_METHODS.map((m) => (
              <label
                key={m.value}
                className={`flex cursor-pointer items-center gap-3 rounded-lg border p-3 text-sm ${
                  payment === m.value ? "border-brand-500 bg-brand-50" : "border-slate-300"
                }`}
              >
                <input
                  type="radio"
                  name="payment"
                  checked={payment === m.value}
                  onChange={() => setPayment(m.value)}
                />
                {m.label}
              </label>
            ))}
          </div>
          <div className="flex gap-3">
            <Button variant="outline" onClick={() => setStep(1)} className="flex-1">
              Back
            </Button>
            <Button onClick={() => setStep(3)} className="flex-1">
              Review order
            </Button>
          </div>
        </div>
      )}

      {/* Step 3: Review */}
      {step === 3 && address && (
        <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-6">
          <h2 className="font-semibold text-slate-900">Review your order</h2>

          <div className="space-y-1 text-sm">
            {cart.items.map((item) => (
              <div key={item.product_id} className="flex justify-between">
                <span className="text-slate-600">
                  {item.product_name} × {item.quantity}
                </span>
                <span className="font-medium">{formatPrice(item.subtotal)}</span>
              </div>
            ))}
          </div>

          <div className="border-t border-slate-200 pt-3 text-sm">
            <p className="text-slate-500">Ship to:</p>
            <p className="text-slate-800">
              {address.street}, {address.city}, {address.state} {address.zip}, {address.country}
            </p>
            <p className="mt-2 text-slate-500">
              Payment: <span className="text-slate-800">{payment.replace("_", " ")}</span>
            </p>
          </div>

          <div className="flex justify-between border-t border-slate-200 pt-3 text-base font-bold">
            <span>Total</span>
            <span>{formatPrice(cart.total)}</span>
          </div>

          <div className="flex gap-3">
            <Button variant="outline" onClick={() => setStep(2)} className="flex-1">
              Back
            </Button>
            <Button
              onClick={() => createOrder.mutate()}
              disabled={createOrder.isPending}
              className="flex-1"
            >
              {createOrder.isPending ? "Placing order..." : "Place order"}
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
