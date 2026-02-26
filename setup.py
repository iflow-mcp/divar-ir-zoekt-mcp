from setuptools import setup, find_packages

setup(
    packages=['zoekt_mcp', 'zoekt_mcp.backends', 'zoekt_mcp.core', 'zoekt_mcp.prompts'],
    package_dir={'zoekt_mcp': 'src'},
    include_package_data=True,
    package_data={'zoekt_mcp.prompts': ['*.yaml']},
)