import type { Metadata } from "next";
import "leaflet/dist/leaflet.css";
import "./globals.css";
import { FogRouteProvider } from "@/context/FogRouteContext";
import { AppShell } from "@/components/layout/AppShell";

export const metadata: Metadata = {
  title: "FogRoute | Weather-Aware Highway Logistics & Dispatch Intelligence",
  description:
    "Fog-aware highway logistics and dispatch decision-support platform for the NH19 Delhi–Agra–Kanpur corridor.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <FogRouteProvider>
          <AppShell>{children}</AppShell>
        </FogRouteProvider>
      </body>
    </html>
  );
}
