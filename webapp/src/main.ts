// SPDX-FileCopyrightText: 2026 Stefan Kremer
// SPDX-License-Identifier: GPL-3.0-or-later
import { mount } from 'svelte';
import App from './ui/App.svelte';
import { app } from './ui/state.svelte';
import './ui/theme.css';

mount(App, { target: document.getElementById('app')! });
void app.start();
