"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { EmptyState, Spinner, StatusBadge } from "@/components/ui/misc";
import { api } from "@/lib/api";
import { formatDateTime, formatPrice } from "@/lib/utils";
import { useAuth } from "@/store/auth";

export default function OrdersPage() {
  const router = useRouter();
  const { user, isHydrated } = useAuth();

  const { data, isLoading } = useQuery({
    queryKey: ["orders"],
    queryFn: () => api.listOrders({ page_size: 50 }),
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

  if (!data || data.data.length === 0) {
    return (
      <EmptyState
        title="No orders yet"
        description="When you place an order, it will appear here."
        action={{ label: "Start shopping", href: "/products" }}
      />
    );
  }

  return (
    <div>
      <h1 className="mb-6 text-2xl font-bold text-slate-900">My orders</h1>
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <table className="w-full text-sm">
          <thead className="border-b border-slate-200 bg-slate-50 text-left text-slate-500">
            <tr>
              <th className="px-4 py-3 font-medium">Order</th>
              <th className="px-4 py-3 font-medium">Date</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 text-right font-medium">Total</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {data.data.map((o) => (
              <tr
                key={o.id}
                className="cursor-pointer hover:bg-slate-50"
                onClick={() => router.push(`/orders/${o.id}`)}
              >
                <td className="px-4 py-3">
                  <Link href={`/orders/${o.id}`} className="font-mono text-brand-600">
                    #{o.id.slice(0, 8)}
                  </Link>
                </td>
                <td className="px-4 py-3 text-slate-600">{formatDateTime(o.created_at)}</td>
                <td className="px-4 py-3">
                  <StatusBadge status={o.status} />
                </td>
                <td className="px-4 py-3 text-right font-semibold">
                  {formatPrice(o.total_amount)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
