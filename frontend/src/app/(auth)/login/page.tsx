"use client";

import { Authenticator } from "@aws-amplify/ui-react";
import { useRouter } from "next/navigation";
import "@aws-amplify/ui-react/styles.css";

export default function LoginPage() {
  const router = useRouter();

  return (
    <div className="min-h-screen bg-gray-950 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-white">Enterprise IDP</h1>
          <p className="text-gray-400 text-sm mt-1">Processamento Inteligente de Documentos</p>
        </div>
        <Authenticator
          loginMechanisms={["email"]}
          signUpAttributes={["email"]}
          components={{
            Header: () => null,
          }}
        >
          {({ signOut, user }) => {
            if (user) router.push("/dashboard");
            return null;
          }}
        </Authenticator>
      </div>
    </div>
  );
}
