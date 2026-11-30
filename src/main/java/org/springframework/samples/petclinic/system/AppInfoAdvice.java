/*
 * Copyright 2012-2025 the original author or authors.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package org.springframework.samples.petclinic.system;

import java.util.Locale;

import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.info.BuildProperties;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.bind.annotation.ModelAttribute;

/**
 * Exposes the stand environment ({@code app.env}: dev / stage / prod) and the application
 * version (from build-info) to every view: used by the environment banner and the footer.
 */
@ControllerAdvice
class AppInfoAdvice {

	private final String env;

	private final String version;

	AppInfoAdvice(@Value("${app.env:dev}") String env, ObjectProvider<BuildProperties> buildProperties) {
		this.env = env.trim().toLowerCase(Locale.ROOT);
		BuildProperties build = buildProperties.getIfAvailable();
		this.version = (build != null) ? build.getVersion() : "dev";
	}

	@ModelAttribute("appEnv")
	String appEnv() {
		return this.env;
	}

	@ModelAttribute("appVersion")
	String appVersion() {
		return this.version;
	}

}
