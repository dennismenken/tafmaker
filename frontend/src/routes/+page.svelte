<script lang="ts">
	import { onMount } from 'svelte';
	import { projectStore } from '$lib/stores';
	import ProjectCard from '$lib/components/ProjectCard.svelte';
	import CreateProjectModal from '$lib/components/CreateProjectModal.svelte';
	import { AlertTriangle, PackageOpen } from '@lucide/svelte';
	
	let showCreateModal = $state(false);
	
	onMount(() => {
		projectStore.loadProjects();
	});
</script>

<svelte:head>
	<title>Projekte | TAFmaker</title>
</svelte:head>

<div class="page">
	<div class="page-header">
		<div>
			<h1 class="page-title">Meine Projekte</h1>
			<p class="page-subtitle">Erstelle TAF-Dateien für deine Custom-Toniebox-Tags</p>
		</div>
		<button class="btn btn-primary btn-lg" onclick={() => showCreateModal = true}>
			<span>+</span>
			Neues Projekt
		</button>
	</div>
	
	{#if projectStore.loading}
		<div class="loading">
			<div class="spinner"></div>
			<span>Projekte werden geladen...</span>
		</div>
	{:else if projectStore.error}
		<div class="error-box">
			<span class="error-icon"><AlertTriangle size={20} /></span>
			<span>{projectStore.error}</span>
			<button class="btn btn-ghost btn-sm" onclick={() => projectStore.loadProjects()}>
				Erneut versuchen
			</button>
		</div>
	{:else if projectStore.projects.length === 0}
		<div class="empty-state">
			<div class="empty-icon"><PackageOpen size={64} /></div>
			<h2>Noch keine Projekte</h2>
			<p>Erstelle dein erstes Projekt um loszulegen!</p>
			<button class="btn btn-primary" onclick={() => showCreateModal = true}>
				Projekt erstellen
			</button>
		</div>
	{:else}
		<div class="projects-grid">
			{#each projectStore.projects as project (project.id)}
				<ProjectCard {project} />
			{/each}
		</div>
	{/if}
</div>

{#if showCreateModal}
	<CreateProjectModal onclose={() => showCreateModal = false} />
{/if}

<style>
	.page {
		animation: fadeIn 0.3s ease-out;
	}
	
	.page-header {
		display: flex;
		align-items: flex-start;
		justify-content: space-between;
		margin-bottom: 32px;
	}
	
	.page-title {
		font-size: 32px;
		font-weight: 700;
		margin-bottom: 4px;
	}
	
	.page-subtitle {
		color: var(--color-text-muted);
		font-size: 16px;
	}
	
	.loading {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 16px;
		padding: 80px 20px;
		color: var(--color-text-muted);
	}
	
	.spinner {
		width: 40px;
		height: 40px;
		border: 3px solid var(--color-border);
		border-top-color: var(--color-primary);
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}
	
	.error-box {
		display: flex;
		align-items: center;
		gap: 12px;
		padding: 16px 20px;
		background: rgba(255, 71, 87, 0.1);
		border: 1px solid var(--color-error);
		border-radius: var(--radius-md);
		color: var(--color-error);
	}
	
	.error-icon {
		display: flex;
		align-items: center;
	}
	
	.empty-state {
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		text-align: center;
		padding: 80px 20px;
	}
	
	.empty-icon {
		display: flex;
		align-items: center;
		justify-content: center;
		color: var(--color-text-dim);
		margin-bottom: 16px;
	}
	
	.empty-state h2 {
		font-size: 24px;
		margin-bottom: 8px;
	}
	
	.empty-state p {
		color: var(--color-text-muted);
		margin-bottom: 24px;
	}
	
	.projects-grid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
		gap: 20px;
	}
</style>

