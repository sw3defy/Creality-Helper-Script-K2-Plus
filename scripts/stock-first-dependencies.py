#!/usr/bin/env python3
"""Reusable, consent-based dependency resolution for future feature handlers."""

import sys

sys.dont_write_bytecode = True
import re


class DependencyError(RuntimeError):
    pass


class DependencyManager:
    def __init__(self, feature_specs, ui, integrity_check=None, logger=None):
        self.specs = {}
        for item in feature_specs:
            feature_id = item.get("id") if isinstance(item, dict) else None
            if (not isinstance(feature_id, str) or
                    not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", feature_id)):
                raise DependencyError("Feature identifier is invalid.")
            if feature_id in self.specs:
                raise DependencyError("Duplicate feature identifier: " + feature_id)
            self.specs[feature_id] = item
        self.ui = ui
        self.integrity_check = integrity_check or (lambda: 0)
        self.logger = logger or (lambda _event, _details: None)
        self._resolved = set()
        self._newly_installed = []
        self._stack = []

    @staticmethod
    def _version_tuple(version):
        if not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", version):
            return None
        return tuple(int(part) for part in version.split("."))

    def _version_ok(self, actual, requirement):
        if not requirement:
            return True
        if not isinstance(requirement, dict) or set(requirement) - {"min", "max"}:
            return False
        parsed = self._version_tuple(actual)
        if parsed is None:
            return False
        minimum = self._version_tuple(requirement.get("min"))
        maximum = self._version_tuple(requirement.get("max"))
        if ((requirement.get("min") is not None and minimum is None) or
                (requirement.get("max") is not None and maximum is None) or
                (minimum is not None and maximum is not None and minimum > maximum)):
            return False
        if minimum is not None and parsed < minimum:
            return False
        if maximum is not None and parsed > maximum:
            return False
        return True

    def _spec(self, feature_id):
        if feature_id not in self.specs:
            raise DependencyError("Unknown feature or dependency: " + feature_id)
        spec = self.specs[feature_id]
        for key in ("name", "required", "optional", "compatible", "installed",
                    "healthy", "version", "install", "verify", "remove"):
            if key not in spec:
                raise DependencyError("Feature definition is incomplete: " + feature_id)
        return spec

    def _check_compatibility(self, spec):
        if not spec["compatible"]():
            self.logger("incompatible", {"feature_id": spec["id"]})
            raise DependencyError(spec["name"] + " is not compatible with this printer.")

    def _perform(self, spec, action):
        self.ui.progress("Verifying stock integrity before {}...".format(action))
        if self.integrity_check() != 0:
            raise DependencyError("Stock integrity verification failed before " + action + ".")
        try:
            self.ui.progress("{} {}...".format(action.title(), spec["name"]))
            result = spec[action]()
        except Exception as error:
            self.logger("operation_exception", {"feature_id": spec["id"],
                                                 "action": action,
                                                 "error": repr(error)})
            raise DependencyError(spec["name"] + " could not be " + action + ".") from error
        if self.integrity_check() != 0:
            raise DependencyError("Stock integrity verification failed after " + action + ".")
        self.ui.progress("Verifying {}...".format(spec["name"]))
        return result

    def _rollback_spec(self, spec):
        try:
            if self.integrity_check() != 0:
                return False
            spec["remove"]()
            if self.integrity_check() != 0:
                return False
            return not spec["installed"]()
        except Exception as error:
            self.logger("rollback_failed", {"feature_id": spec["id"],
                                             "error": repr(error)})
            return False

    def _rollback_new(self):
        recovered = True
        for spec in reversed(self._newly_installed):
            verified = self._rollback_spec(spec)
            recovered = recovered and verified
            self.logger("dependency_rollback", {"feature_id": spec["id"],
                                                  "verified": verified})
        self._newly_installed = []
        return recovered

    def _ensure(self, feature_id, requirement=None):
        if feature_id in self._stack:
            cycle = " -> ".join(self._stack + [feature_id])
            raise DependencyError("Circular dependency detected: " + cycle)
        if feature_id in self._resolved:
            spec = self._spec(feature_id)
            if not self._version_ok(spec["version"](), requirement):
                raise DependencyError("Required version of " + spec["name"] + " is unavailable.")
            return True

        spec = self._spec(feature_id)
        self._check_compatibility(spec)
        current_version = spec["version"]()
        if spec["installed"]():
            if self._version_ok(current_version, requirement) and spec["healthy"]():
                self._resolved.add(feature_id)
                self.logger("dependency_reused", {"feature_id": feature_id,
                                                   "version": current_version})
                return True
            updating = not self._version_ok(current_version, requirement)
            action = "update" if updating else "repair"
            handler = spec.get(action)
            restore = spec.get("restore")
            if not callable(handler) or not callable(restore):
                raise DependencyError(spec["name"] +
                                      " requires a validated reversible " + action + " handler.")
            self._stack.append(feature_id)
            try:
                if not self._ensure_required(spec):
                    return False
            finally:
                self._stack.pop()
            message = ("This will update {} to a compatible version." if updating else
                       "This will repair {} because its installation is not healthy.").format(
                           spec["name"])
            if not self.ui.confirm(message, "Do you want to proceed: yes (y) / no (n)?"):
                return False
            action_started = False
            try:
                if self.integrity_check() != 0:
                    raise DependencyError("Stock integrity verification failed before " + action + ".")
                action_started = True
                handler(requirement) if updating else handler()
                if (self.integrity_check() != 0 or not spec["verify"]() or
                        not self._version_ok(spec["version"](), requirement)):
                    raise DependencyError(spec["name"] + " " + action + " verification failed.")
            except Exception as error:
                restored = self.integrity_check() == 0 and spec["healthy"]()
                if action_started:
                    try:
                        restore()
                        restored = self.integrity_check() == 0 and spec["healthy"]()
                    except Exception:
                        restored = False
                if not restored:
                    raise DependencyError(spec["name"] + " " + action +
                                          " failed and recovery could not be verified.") from error
                if isinstance(error, DependencyError):
                    raise
                raise DependencyError(spec["name"] + " " + action + " failed; prior state recovered.") from error
            self._resolved.add(feature_id)
            return True

        self._stack.append(feature_id)
        try:
            if not self._ensure_required(spec):
                return False
        finally:
            self._stack.pop()

        question = "Do you want to install {} first: yes (y) / no (n)?".format(spec["name"])
        explanation = "This requires {} to be installed.".format(spec["name"])
        if not self.ui.confirm(explanation, question):
            return False
        self.ui.status("WARN", "Missing dependency: {}.".format(spec["name"]))
        self.logger("dependency_install_started", {"feature_id": feature_id})
        self._newly_installed.append(spec)
        if self._perform(spec, "install") is False or not spec["verify"]():
            raise DependencyError(spec["name"] + " installation verification failed.")
        if not self._version_ok(spec["version"](), requirement):
            raise DependencyError(spec["name"] + " installation did not meet its required version.")
        if self.integrity_check() != 0:
            raise DependencyError("Stock integrity verification failed after installing " + spec["name"] + ".")
        self._resolved.add(feature_id)
        self.logger("dependency_installed", {"feature_id": feature_id,
                                              "version": spec["version"]()})
        return True

    def _ensure_required(self, spec):
        for dependency in spec["required"]:
            if isinstance(dependency, str):
                dependency_id, requirement = dependency, None
            else:
                dependency_id = dependency["id"]
                requirement = dependency.get("version")
            if not self._ensure(dependency_id, requirement):
                return False
        for dependency in spec["optional"]:
            dependency_id = dependency if isinstance(dependency, str) else dependency["id"]
            optional = self._spec(dependency_id)
            if not (optional["installed"]() and optional["healthy"]()):
                self.ui.status("INFO", "Optional dependency {} was left unchanged.".format(
                    optional["name"]))
        return True

    def install(self, feature_id):
        self._resolved = set()
        self._newly_installed = []
        self._stack = []
        feature = self._spec(feature_id)
        try:
            self._check_compatibility(feature)
            if not self._ensure_required(feature):
                # Previously consented dependencies remain usable on their own.
                kept = bool(self._newly_installed)
                self._newly_installed = []
                explanation = "The requested feature was not installed."
                if kept:
                    explanation += " Dependencies you approved remain installed and verified."
                self.ui.final_result("Operation cancelled", explanation)
                return {"result": "cancelled", "recovered": True}
            if feature["installed"]() and feature["healthy"]():
                self.ui.status("INFO", feature["name"] + " is already installed and healthy.")
                self._newly_installed = []
                return {"result": "already_installed", "recovered": True}
            if feature["installed"]():
                repair = feature.get("repair")
                restore = feature.get("restore")
                if not callable(repair) or not callable(restore):
                    raise DependencyError(feature["name"] +
                                          " needs a validated reversible repair handler.")
                if not self.ui.confirm("This will repair {} because its installation is not healthy.".format(
                        feature["name"]), "Do you want to proceed: yes (y) / no (n)?"):
                    self._newly_installed = []
                    return {"result": "cancelled", "recovered": True}
                if self.integrity_check() != 0:
                    raise DependencyError("Stock integrity verification failed before repair.")
                try:
                    repair()
                    if self.integrity_check() != 0 or not feature["verify"]():
                        raise DependencyError(feature["name"] + " repair verification failed.")
                except Exception as error:
                    try:
                        restore()
                        restored = self.integrity_check() == 0 and feature["healthy"]()
                    except Exception:
                        restored = False
                    if not restored:
                        raise DependencyError(feature["name"] +
                                              " repair failed and recovery could not be verified.") from error
                    raise
                self._newly_installed = []
                return {"result": "success", "recovered": True}
            if not self.ui.confirm("This will install {}.".format(feature["name"]),
                                   "Do you want to proceed: yes (y) / no (n)?"):
                kept = bool(self._newly_installed)
                self._newly_installed = []
                explanation = "The requested feature was not installed."
                if kept:
                    explanation += " Dependencies you approved remain installed and verified."
                self.ui.final_result("Operation cancelled", explanation)
                return {"result": "cancelled", "recovered": True}
            self.logger("feature_install_started", {"feature_id": feature_id})
            try:
                if self._perform(feature, "install") is False or not feature["verify"]():
                    raise DependencyError(feature["name"] + " installation verification failed.")
                if self.integrity_check() != 0:
                    raise DependencyError("Stock integrity verification failed after installation.")
            except DependencyError:
                if not self._rollback_spec(feature):
                    raise DependencyError(feature["name"] +
                                          " installation failed and recovery could not be verified.")
                raise
            self._newly_installed = []
            self.logger("feature_installed", {"feature_id": feature_id,
                                               "version": feature["version"]()})
            self.ui.final_result("Installation successful", feature["name"] +
                                 " passed its verification checks.", success=True)
            return {"result": "success", "recovered": True}
        except DependencyError as error:
            recovered = self._rollback_new()
            self.ui.error(str(error))
            self.ui.status("OK" if recovered else "FAIL",
                           "Recovery verified." if recovered else
                           "Recovery could not be verified; attention is required.")
            return {"result": "failed", "recovered": recovered,
                    "error": str(error)}

    def update(self, feature_id, target_version=None):
        spec = self._spec(feature_id)
        self._resolved = set()
        self._newly_installed = []
        self._stack = []
        if not spec["installed"]():
            return {"result": "failed", "recovered": True,
                    "error": spec["name"] + " is not installed."}
        if not callable(spec.get("update")) or not callable(spec.get("restore")):
            return {"result": "failed", "recovered": True,
                    "error": spec["name"] + " has no validated reversible update handler."}
        self._check_compatibility(spec)
        if not spec["healthy"]():
            return {"result": "failed", "recovered": True,
                    "error": spec["name"] + " must be repaired before it can be updated."}
        self._stack.append(feature_id)
        try:
            if not self._ensure_required(spec):
                kept = bool(self._newly_installed)
                self._newly_installed = []
                explanation = "The update was cancelled."
                if kept:
                    explanation += " Dependencies you approved remain installed and verified."
                self.ui.final_result("Operation cancelled", explanation)
                return {"result": "cancelled", "recovered": True}
        finally:
            self._stack.pop()
        current = spec["version"]()
        if not self.ui.confirm(
                "{} is currently installed.\nInstalled version: {}\nTarget version: {}\n"
                "This will update {}.".format(spec["name"], current,
                                               target_version or "UNKNOWN", spec["name"]),
                "Do you want to proceed: yes (y) / no (n)?"):
            kept = bool(self._newly_installed)
            self._newly_installed = []
            explanation = "The update was cancelled."
            if kept:
                explanation += " Dependencies you approved remain installed and verified."
            self.ui.final_result("Operation cancelled", explanation)
            return {"result": "cancelled", "recovered": True}
        update_started = False
        try:
            if self.integrity_check() != 0:
                raise DependencyError("Stock integrity verification failed before update.")
            update_started = True
            spec["update"](target_version)
            if (self.integrity_check() != 0 or not spec["verify"]() or
                    (target_version is not None and spec["version"]() != target_version)):
                raise DependencyError(spec["name"] + " update verification failed.")
            self.logger("feature_updated", {"feature_id": feature_id,
                                             "installed_version": current,
                                             "target_version": spec["version"]()})
            self._newly_installed = []
            self.ui.final_result("Update successful", spec["name"] +
                                 " passed its verification checks.", success=True)
            return {"result": "success", "recovered": True}
        except Exception as error:
            recovered = self.integrity_check() == 0 and spec["healthy"]()
            if update_started:
                try:
                    spec["restore"]()
                    recovered = self.integrity_check() == 0 and spec["healthy"]()
                except Exception:
                    recovered = False
            if self._newly_installed:
                recovered = self._rollback_new() and recovered
            self.logger("feature_update_failed", {"feature_id": feature_id,
                                                   "recovered": recovered,
                                                   "error": repr(error)})
            self.ui.final_result("Update failed", "Previous state recovery was {}.".format(
                "verified" if recovered else "not verified; attention is required."))
            return {"result": "failed", "recovered": recovered,
                    "error": str(error)}

    def remove(self, feature_id):
        spec = self._spec(feature_id)
        if not spec["installed"]():
            return {"result": "failed", "recovered": True,
                    "error": spec["name"] + " is not installed."}
        for dependent in self.specs.values():
            if not dependent["installed"]():
                continue
            for requirement in dependent["required"]:
                dependency_id = requirement if isinstance(requirement, str) else requirement.get("id")
                if dependency_id == feature_id:
                    return {"result": "failed", "recovered": True,
                            "error": "Cannot remove {}; installed {} depends on it.".format(
                                spec["name"], dependent["name"])}
        if not self.ui.confirm("This will remove {}.".format(spec["name"]),
                               "Do you want to proceed: yes (y) / no (n)?"):
            self.ui.final_result("Operation cancelled", spec["name"] + " was not removed.")
            return {"result": "cancelled", "recovered": True}
        try:
            if self.integrity_check() != 0:
                raise DependencyError("Stock integrity verification failed before removal.")
            self.ui.progress("Removing {}...".format(spec["name"]))
            spec["remove"]()
            if self.integrity_check() != 0 or spec["installed"]():
                raise DependencyError(spec["name"] + " removal verification failed.")
            self.logger("feature_removed", {"feature_id": feature_id})
            self.ui.final_result("Removal successful", spec["name"] +
                                 " removal was verified.", success=True)
            return {"result": "success", "recovered": True}
        except Exception as error:
            return {"result": "failed", "recovered": False,
                    "error": str(error)}
