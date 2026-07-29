"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect } from "react";

import { Spinner, StatusBadge } from "@/components/ui/misc";
import { api } from "@/lib/api";
import { ORDER_STATUS_FLOW } from "@/lib/types";
import { formatDateTime, formatPrice } from "@/lib/utils";
import { useAuth } from "@/store/auth";

export default function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { user, isHydrated } = useAuth();

  const { data: order, isLoading, isError } = useQuery({
    queryKey: ["order", id],
    queryFn: () => api.getOrder(id),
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
  if (isError || !order) {
    return <p className="py-20 text-center text-slate-500">Order not found.</p>;
  }

  const currentStep = ORDER_STATUS_FLOW.indexOf(
    order.status as (typeof ORDER_STATUS_FLOW)[number],
  );
  const cancelled = order.status === "cancelled" || order.status === "refunded";

  return (
    <div className="mx-auto max-w-3xl">
      <Link href="/orders" className="mb-4 inline-flex items-center gap-1 text-sm text-slate-500 hover:text-brand-600">
        <ArrowLeft className="h-4 w-4" /> Back to orders
      </Link>

      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Order #{order.id.slice(0, 8)}</h1>
          <p className="mt-1 text-sm text-slate-500">{formatDateTime(order.created_at)}</p>
        </div>
        <StatusBadge status={order.status} />
      </div>

      {/* Status timeline */}
      {!cancelled && (
        <div className="mt-6 flex items-center">
          {ORDER_STATUS_FLOW.map((status, i) => (
            <div key={status} className="flex flex-1 items-center last:flex-none">
              <div className="flex flex-col items-center">
                <span
                  className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${
                    i <= currentStep ? "bg-brand-600 text-white" : "bg-slate-200 text-slate-400"
                  }`}
                >
                  {i + 1}
                </span>
                <span className="mt-1 text-[11px] capitalize text-slate-500">{status}</span>
              </div>
              {i < ORDER_STATUS_FLOW.length - 1 && (
                <div
                  className={`h-0.5 flex-1 ${i < currentStep ? "bg-brand-600" : "bg-slate-200"}`}
                />
              )}
            </div>
          ))}
        </div>
      )}

      {/* Items */}
      <div className="mt-8 rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="mb-3 font-semibold text-slate-900">Items</h2>
        <div className="divide-y divide-slate-100">
          {order.items.map((item) => (
            <div key={item.id} className="flex items-center justify-between py-3 text-sm">
              <Link
                href={`/products/${item.product_id}`}
                className="text-slate-700 hover:text-brand-600"
              >
                {item.product_name ?? "Product"} × {item.quantity}
              </Link>
              <span className="font-medium">
                {formatPrice(Number(item.unit_price) * item.quantity)}
              </span>
            </div>
          ))}
        </div>
        <div className="mt-3 flex justify-between border-t border-slate-200 pt-3 font-bold">
          <span>Total</span>
          <span>{formatPrice(order.total_amount)}</span>
        </div>
      </div>

      {/* Shipping + payment */}
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 text-sm">
          <h3 className="mb-2 font-semibold text-slate-900">Shipping address</h3>
          <p className="text-slate-600">
            {order.shipping_address.street}
            <br />
            {order.shipping_address.city}, {order.shipping_address.state}{" "}
            {order.shipping_address.zip}
            <br />
            {order.shipping_address.country}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 text-sm">
          <h3 className="mb-2 font-semibold text-slate-900">Payment</h3>
          <p className="capitalize text-slate-600">
            Method: {order.payment_method?.replace("_", " ") ?? "—"}
          </p>
          {order.payments[0] && (
            <p className="mt-1 text-slate-600">
              Status: <span className="capitalize">{order.payments[0].status}</span>
              <br />
              Ref: <span className="font-mono text-xs">{order.payments[0].provider_ref}</span>
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
