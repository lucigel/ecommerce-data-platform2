"use client";

import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/misc";
import { api, ApiError } from "@/lib/api";
import type { Address } from "@/lib/types";
import { useAuth } from "@/store/auth";

interface ProfileForm {
  name: string;
  phone: string;
  street: string;
  city: string;
  state: string;
  zip: string;
  country: string;
}

export default function ProfilePage() {
  const router = useRouter();
  const { user, isHydrated, loadUser } = useAuth();

  const { register, handleSubmit, reset } = useForm<ProfileForm>();

  useEffect(() => {
    if (isHydrated && !user) router.replace("/login");
  }, [isHydrated, user, router]);

  useEffect(() => {
    if (user) {
      const a = user.address;
      reset({
        name: user.name,
        phone: user.phone ?? "",
        street: a?.street ?? "",
        city: a?.city ?? "",
        state: a?.state ?? "",
        zip: a?.zip ?? "",
        country: a?.country ?? "",
      });
    }
  }, [user, reset]);

  const mutation = useMutation({
    mutationFn: (data: ProfileForm) => {
      const address: Address = {
        street: data.street,
        city: data.city,
        state: data.state,
        zip: data.zip,
        country: data.country,
      };
      return api.updateProfile({ name: data.name, phone: data.phone || undefined, address });
    },
    onSuccess: async () => {
      await loadUser();
      toast.success("Profile updated");
    },
    onError: (e: ApiError) => toast.error(e.message),
  });

  if (!isHydrated) {
    return (
      <div className="flex justify-center py-20">
        <Spinner className="h-8 w-8" />
      </div>
    );
  }
  if (!user) return null;

  return (
    <div className="mx-auto max-w-xl">
      <h1 className="mb-6 text-2xl font-bold text-slate-900">My profile</h1>

      <form
        onSubmit={handleSubmit((d) => mutation.mutate(d))}
        className="space-y-5 rounded-xl border border-slate-200 bg-white p-6"
      >
        <div>
          <label className="mb-1 block text-sm text-slate-600">Email</label>
          <Input value={user.email} disabled />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="mb-1 block text-sm text-slate-600">Name</label>
            <Input {...register("name")} />
          </div>
          <div>
            <label className="mb-1 block text-sm text-slate-600">Phone</label>
            <Input {...register("phone")} />
          </div>
        </div>

        <div className="border-t border-slate-200 pt-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-700">Default shipping address</h2>
          <div className="space-y-3">
            <Input placeholder="Street" {...register("street")} />
            <div className="grid grid-cols-2 gap-3">
              <Input placeholder="City" {...register("city")} />
              <Input placeholder="State" {...register("state")} />
              <Input placeholder="ZIP" {...register("zip")} />
              <Input placeholder="Country" {...register("country")} />
            </div>
          </div>
        </div>

        <Button type="submit" size="lg" disabled={mutation.isPending}>
          {mutation.isPending ? "Saving..." : "Save changes"}
        </Button>
      </form>
    </div>
  );
}
