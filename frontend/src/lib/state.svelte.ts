import { apiEndpoint } from '#lib/config.js';
import type { Route } from '#lib/types/route.js';

export const BASEMAP_KEYS = ['graybeard', 'colorful'] as const;
export type BasemapKey = (typeof BASEMAP_KEYS)[number];

export type RouteViewMode = 'selected' | 'compare';

export const routesState = $state({
	routes: [] as Route[],
	availableRoutes: [] as Route[],
	isLoadingRoutes: false,
	focusedRouteId: null as number | null,
	isSidebarOpen: true,
	viewMode: 'selected' as RouteViewMode,
	selectedBasemap: 'graybeard' as BasemapKey
});

export async function loadRoutes(userID: number | undefined) {
	if (!userID) {
		routesState.availableRoutes = [];
		return;
	}

	routesState.isLoadingRoutes = true;
	try {
		const res = await fetch(apiEndpoint('/route_details'), { credentials: 'include' });
		const data: unknown = await res.json();
		routesState.availableRoutes = Array.isArray(data) ? data : [];
	} catch {
		routesState.availableRoutes = [];
	} finally {
		routesState.isLoadingRoutes = false;
	}
}
