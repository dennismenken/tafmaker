<script lang="ts">
	import '../app.css';
	import { Music } from '@lucide/svelte';
	
	let { children } = $props();
</script>

<div class="app">
	<header class="header">
		<a href="/" class="logo">
			<span class="logo-icon"><Music size={28} /></span>
			<span class="logo-text">TAFmaker</span>
		</a>
		<nav class="nav">
			<a href="/" class="nav-link">Projekte</a>
		</nav>
	</header>
	
	<main class="main">
		{@render children()}
	</main>
</div>

<style>
	.app {
		min-height: 100vh;
		display: flex;
		flex-direction: column;
	}
	
	.header {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 16px 32px;
		background: var(--color-bg);
		border-bottom: 1px solid var(--color-border);
		position: sticky;
		top: 0;
		z-index: 100;
	}
	
	.logo {
		display: flex;
		align-items: center;
		gap: 12px;
		text-decoration: none;
		color: var(--color-text);
	}
	
	.logo-icon {
		display: flex;
		align-items: center;
		color: var(--color-primary);
	}
	
	.logo-text {
		font-size: 22px;
		font-weight: 700;
		background: linear-gradient(135deg, var(--color-primary), var(--color-accent));
		-webkit-background-clip: text;
		-webkit-text-fill-color: transparent;
		background-clip: text;
	}
	
	.nav {
		display: flex;
		gap: 24px;
	}
	
	.nav-link {
		color: var(--color-text-muted);
		text-decoration: none;
		font-weight: 500;
		transition: color var(--transition-fast);
	}
	
	.nav-link:hover {
		color: var(--color-text);
	}
	
	.main {
		flex: 1;
		padding: 32px;
		max-width: 1400px;
		margin: 0 auto;
		width: 100%;
	}
</style>

