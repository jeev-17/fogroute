"use client";

import dynamic from "next/dynamic";
import { LoadingState } from "@/components/ui/Primitives";

export const CorridorMap = dynamic(
  () => import("@/components/map/CorridorMapInner"),
  {
    ssr: false,
    loading: () => <LoadingState label="Initializing NH19 corridor map..." />,
  }
);
