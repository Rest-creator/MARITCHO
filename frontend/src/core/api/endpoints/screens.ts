import { apiRequest } from "@/core/api/http";
import {
  type WorkerHomeScreen,
  workerHomeScreenSchema,
  type WorkerWorkScreen,
  workerWorkScreenSchema,
} from "@/core/api/schemas";

export function fetchWorkerWorkScreen(): Promise<WorkerWorkScreen> {
  return apiRequest("/screens/worker-work", { schema: workerWorkScreenSchema });
}

export function fetchWorkerHomeScreen(): Promise<WorkerHomeScreen> {
  return apiRequest("/screens/worker-home", { schema: workerHomeScreenSchema });
}
