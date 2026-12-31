import nosarch.engine.aur
import nosarch.engine.command
import nosarch.engine.module
import nosarch.engine.output
import nosarch.engine.pacman_db
import nosarch.engine.setup

packages = nosarch.engine.module.declares("aur")
custom_packages = nosarch.engine.module.declares("custom")

# install.sh installs this with `pacman -U`. It is foreign, and the declaration does not list it:
# apply does not build it. Leaving it out of this set makes the step remove it, which
# deletes the program that is running.
_INSTALLER_PACKAGES: frozenset[str] = frozenset({"nosarch"})


def _custom_infos(ctx: nosarch.engine.setup.Context, names: set[str]) -> dict[str, nosarch.engine.aur.PackageInfo]:
    settings: nosarch.engine.setup.AurSettings = ctx.setup.aur
    infos: dict[str, nosarch.engine.aur.PackageInfo] = {}
    unavailable: list[str] = []

    for name in sorted(names):
        directory: str | None = None
        if settings.custom_pkgbuild_dir is not None:
            directory = settings.custom_pkgbuild_dir(name, not ctx.dry_run)

        if directory is None:
            unavailable.append(name)
            continue

        infos[name] = nosarch.engine.aur.custom_info(name, directory, settings.build_user)

    if unavailable:
        if not ctx.dry_run:
            raise nosarch.engine.aur.AurError(f"No PKGBUILD found for custom packages: {', '.join(unavailable)}.")

        nosarch.engine.output.print_list("Custom packages not fetched yet, so not checked for upgrades:", unavailable)

    return infos


def _build_and_install(
    ctx: nosarch.engine.setup.Context,
    resolver: nosarch.engine.aur.Resolver,
    targets: set[str],
    explicit: set[str],
    installed: dict[str, nosarch.engine.pacman_db.LocalPackage],
) -> None:
    settings: nosarch.engine.setup.AurSettings = ctx.setup.aur
    plan: nosarch.engine.aur.Plan = resolver.resolve(targets)
    builder: nosarch.engine.aur.Builder = nosarch.engine.aur.Builder(settings, ctx.state)

    def build_requirements(name: str) -> set[str]:
        required: set[str] = plan.runtime_closure(plan.build_needs[name])
        return required if settings.clean_chroot else required - set(installed)

    to_install: set[str] = targets | (plan.runtime_closure(targets) - set(installed))

    needed: set[str] = set(to_install)
    changed: bool = True
    while changed:
        changed = False
        for name in tuple(needed):
            if builder.cached(plan.infos[name]) is None and not build_requirements(name) <= needed:
                needed |= build_requirements(name)
                changed = True

    to_build: list[str] = [
        name for name in plan.build_order if name in needed and builder.cached(plan.infos[name]) is None
    ]

    nosarch.engine.output.print_list("Foreign packages to build:", to_build)
    nosarch.engine.output.print_list("Foreign dependencies to install:", to_install - targets)
    # Without a terminal this goes ahead: custom packages and already reviewed commits need no one, and the review of
    # a new AUR commit stops the build itself.
    if to_build and ctx.setup.aur.confirm_builds and not nosarch.engine.output.prompt_confirm("Proceed?", default=True):
        raise nosarch.engine.aur.AurError("Building was declined.")

    files: dict[str, str] = {}
    installed_for_build: set[str] = set()
    before: set[str] = set(installed)

    builder.prepare()
    try:
        for name in plan.build_order:
            if name not in needed or name in files:
                continue

            info: nosarch.engine.aur.PackageInfo = plan.infos[name]
            cached: str | None = builder.cached(info)
            if cached is not None:
                files[name] = cached
                continue

            members: list[nosarch.engine.aur.PackageInfo] = [
                plan.infos[member]
                for member in plan.build_order
                if plan.infos[member].base == info.base and member in needed and member not in files
            ]
            requirements: set[str] = {
                requirement
                for member in members
                for requirement in build_requirements(member.name)
                if plan.infos[requirement].base != info.base
            }

            if not settings.clean_chroot:
                _install_build_dependencies(members, requirements, files, installed_for_build)

            builder.build(members, [files[requirement] for requirement in sorted(requirements)])
            files.update({member.name: builder.built[member.name] for member in members})
    finally:
        builder.cleanup()

    final: list[str] = [files[name] for name in sorted(to_install) if name not in installed_for_build]
    if final:
        nosarch.engine.output.print_summary("Installing foreign packages.")
        # --ask 4 answers yes to "Remove the conflicting package?", which --noconfirm alone declines. What is declared
        # replaces what was installed by hand.
        nosarch.engine.command.run(["pacman", "-U", "--asdeps", "--noconfirm", "--ask", "4", *final])
    if explicit:
        nosarch.engine.command.run(["pacman", "-D", "--asexplicit", *sorted(explicit)], capture=True)

    if not settings.clean_chroot:
        # Not `pacman -Qqdt`: it exits 1 when there is nothing to list, which warned after every build.
        after: dict[str, nosarch.engine.pacman_db.LocalPackage] = nosarch.engine.pacman_db.local_packages()
        leftovers: set[str] = {
            name for name, pkg in after.items() if name not in before and not pkg.explicit and not pkg.required_by
        }
        if leftovers:
            nosarch.engine.output.print_list("Removing build dependencies:", leftovers)
            nosarch.engine.command.run(["pacman", "-Rns", "--noconfirm", *sorted(leftovers)])


def _install_build_dependencies(
    members: list[nosarch.engine.aur.PackageInfo],
    requirements: set[str],
    files: dict[str, str],
    installed_for_build: set[str],
) -> None:
    foreign_files: list[str] = [files[name] for name in sorted(requirements)]
    if foreign_files:
        nosarch.engine.command.run(["pacman", "-U", "--asdeps", "--noconfirm", *foreign_files])
        installed_for_build.update(requirements)

    dependencies: set[str] = set().union(*(set(member.build_dependencies()) for member in members))
    missing: set[str] = nosarch.engine.aur.unsatisfied_on_host(dependencies)
    from_repos: set[str] = missing - nosarch.engine.aur.repo_unresolvable(missing)
    if from_repos:
        nosarch.engine.command.run(["pacman", "-S", "--needed", "--asdeps", "--noconfirm", *sorted(from_repos)])


def run(ctx: nosarch.engine.setup.Context) -> None:
    nosarch.engine.output.print_summary("Checking foreign packages.")

    settings: nosarch.engine.setup.AurSettings = ctx.setup.aur
    declared_custom: set[str] = ctx.declared("custom")
    declared: set[str] = ctx.declared("aur") | declared_custom

    installed: dict[str, nosarch.engine.pacman_db.LocalPackage] = nosarch.engine.pacman_db.local_packages()
    foreign: dict[str, nosarch.engine.pacman_db.LocalPackage] = {
        name: pkg for name, pkg in installed.items() if not pkg.native
    }
    explicit_foreign: set[str] = {name for name, pkg in foreign.items() if pkg.explicit}
    explicit_native: set[str] = {name for name, pkg in installed.items() if pkg.explicit and pkg.native}
    orphans: set[str] = nosarch.engine.pacman_db.orphans(installed, native=False)
    # A package declared for pacman shows as foreign once its repository drops it or its database is missing. It is
    # still declared, so it is not removed here.
    protected: set[str] = settings.ignored | _INSTALLER_PACKAGES | ctx.declared("pacman")

    remove, demote = nosarch.engine.pacman_db.split_removals(
        installed,
        (explicit_foreign | orphans) - declared - protected,
        keep=declared | explicit_native | (protected & set(foreign)),
    )
    demote -= orphans

    to_install: set[str] = declared - set(foreign) - protected
    to_mark: set[str] = {name for name in declared & set(foreign) if not foreign[name].explicit} - protected

    dry: bool = ctx.dry_run
    nosarch.engine.output.print_list("Removing foreign packages:" if not dry else "Foreign packages to remove:", remove)
    nosarch.engine.output.print_list("Marking foreign packages nothing declares as dependencies:", demote)
    nosarch.engine.output.print_list("Marking declared foreign packages as explicitly installed:", to_mark)
    nosarch.engine.output.print_list(
        "Installing foreign packages:" if not dry else "Foreign packages to install:", to_install
    )

    if dry:
        _custom_infos(ctx, declared_custom & to_install)
        return

    if remove:
        nosarch.engine.command.run(["pacman", "-Rs", "--noconfirm", *sorted(remove)])

    if demote:
        nosarch.engine.command.run(["pacman", "-D", "--asdeps", *sorted(demote)], capture=True)

    if to_mark:
        nosarch.engine.command.run(["pacman", "-D", "--asexplicit", *sorted(to_mark)], capture=True)

    if not to_install:
        return

    # A name declared as an AUR package can be a custom one: `nosarch-package` records both in the same list.
    lookup = settings.custom_pkgbuild_dir
    listed: set[str] = {
        name for name in ctx.declared("aur") if lookup is not None and lookup(name, not ctx.dry_run) is not None
    }
    custom: dict[str, nosarch.engine.aur.PackageInfo] = _custom_infos(ctx, (declared_custom | listed) - protected)
    rpc: nosarch.engine.aur.Rpc = nosarch.engine.aur.Rpc()

    # Such as a package built by hand on another machine, which the pacman hook recorded. The rest still install.
    rpc.fetch(to_install - set(custom))
    unknown: set[str] = {name for name in to_install - set(custom) if rpc.get(name) is None}
    if unknown:
        nosarch.engine.output.print_warning(
            f"Neither in the AUR nor a custom package, so not installed: {', '.join(sorted(unknown))}."
        )
        to_install -= unknown
    if not to_install:
        return

    resolver: nosarch.engine.aur.Resolver = nosarch.engine.aur.Resolver(
        rpc, custom, host_satisfies=not settings.clean_chroot
    )
    _build_and_install(ctx, resolver, to_install, to_install, installed)
