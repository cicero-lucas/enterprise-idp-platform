"use client";

import { useEffect } from "react";
import { useRouter, usePathname } from "next/navigation";
import { getCurrentUser } from "aws-amplify/auth";
import "@/lib/aws-config";

const PUBLIC_PATHS = ["/login", "/auth/callback", "/auth/logout"];

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (PUBLIC_PATHS.includes(pathname)) return;
    getCurrentUser().catch(() => router.push("/login"));
  }, [pathname, router]);

  return <>{children}</>;
}
